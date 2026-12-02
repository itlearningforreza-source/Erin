"""Portfolio optimization API.

Wraps ``erin.market_intel.quant.optimization.OptimizationEngine``.

Honest contract:
  * No fabricated returns. Caller supplies an explicit returns matrix
    (periods x assets). Annualization (252 periods/year) is applied and stated.
  * No market data is silently pulled; symbol-based fetching is a separate,
    clearly-labeled convenience and requires a working data provider.
  * Solver `success`/`message` from scipy is surfaced verbatim.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from erin.api.routers.auth import get_current_user
from erin.market_intel.quant.optimization import (
    OptimizationConfig,
    OptimizationEngine,
    OptimizationMethod,
    RiskMeasure,
)

router = APIRouter(tags=["optimization"])

TRADING_DAYS = 252


class OptimizeRequest(BaseModel):
    assets: List[str] = Field(..., min_length=2, description="Asset names, aligned to columns of `returns`.")
    returns: List[List[float]] = Field(
        ..., description="Returns matrix, periods x assets (e.g. daily simple returns). No fabricated data."
    )
    method: OptimizationMethod = OptimizationMethod.MAX_SHARPE
    risk_measure: RiskMeasure = RiskMeasure.VARIANCE
    weight_min: float = 0.0
    weight_max: float = 1.0
    sum_weights: float = 1.0
    max_turnover: Optional[float] = None
    max_concentration: Optional[float] = None
    target_return: Optional[float] = Field(None, description="Annualized target return.")
    target_risk: Optional[float] = Field(None, description="Annualized target risk (std dev).")
    risk_aversion: float = 1.0
    risk_free_rate: float = 0.02
    transaction_cost_bps: float = 0.0
    current_weights: Optional[Dict[str, float]] = None
    max_iter: int = 1000
    tol: float = 1e-8
    periods_per_year: int = TRADING_DAYS


class OptimizeResult(BaseModel):
    weights: Dict[str, float]
    expected_return_annual: float
    expected_risk_annual: float
    sharpe_ratio: float
    objective_value: float
    success: bool
    message: str
    iterations: int
    method: str
    n_observations: int
    n_assets: int
    periods_per_year: int
    annualization: str
    risk_contributions: Optional[Dict[str, float]] = None
    note: str = (
        "Estimates derived from the supplied returns only; not investment advice; "
        "past returns do not guarantee future results."
    )


def _build_matrix(req: OptimizeRequest) -> np.ndarray:
    if len(req.returns) == 0:
        raise HTTPException(status_code=422, detail="returns matrix is empty.")
    width = len(req.assets)
    try:
        R = np.asarray(req.returns, dtype=float)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"ragged returns matrix: {exc}") from exc
    if R.ndim != 2 or R.shape[1] != width:
        raise HTTPException(
            status_code=422,
            detail=f"returns must be periods x {width} assets; got shape {R.shape}.",
        )
    if not np.isfinite(R).all():
        raise HTTPException(status_code=422, detail="returns contain NaN/inf; provide clean data.")
    n_obs = R.shape[0]
    if n_obs < 2:
        raise HTTPException(status_code=422, detail="Need at least 2 observations per asset.")
    return R


@router.post("/portfolio", response_model=OptimizeResult)
async def optimize_portfolio(
    req: OptimizeRequest,
    current_user=Depends(get_current_user),
) -> OptimizeResult:
    R = _build_matrix(req)
    ppy = req.periods_per_year or TRADING_DAYS
    assets = req.assets
    n_obs = R.shape[0]

    mu_daily = R.mean(axis=0)
    mu_ann = mu_daily * ppy
    # Sample covariance of periodic returns, annualized. Passed explicitly so
    # optimization uses the SAME annualized scale as annualized `mu`.
    cov_periodic = np.cov(R, rowvar=False)
    if cov_periodic.ndim == 0:
        cov_periodic = cov_periodic.reshape(1, 1)
    cov_ann = np.asarray(cov_periodic, dtype=float) * ppy

    engine = OptimizationEngine()
    engine.set_data(R.copy(), list(assets), cov_matrix=cov_ann)

    config = OptimizationConfig(
        method=req.method,
        risk_measure=req.risk_measure,
        weight_min=req.weight_min,
        weight_max=req.weight_max,
        sum_weights=req.sum_weights,
        max_turnover=req.max_turnover,
        max_concentration=req.max_concentration,
        target_return=req.target_return,
        target_risk=req.target_risk,
        risk_aversion=req.risk_aversion,
        risk_free_rate=req.risk_free_rate,
        transaction_cost_bps=req.transaction_cost_bps,
        current_weights=req.current_weights,
        max_iter=req.max_iter,
        tol=req.tol,
        periods_per_year=ppy,
    )

    # HRP has a dedicated path in the engine.
    if req.method == OptimizationMethod.HRP:
        result = engine.optimize_hrp(config)
    else:
        try:
            result = engine.optimize(config)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    w = np.array([result.weights.get(a, 0.0) for a in assets], dtype=float)
    port_return = float(w @ mu_ann)
    port_risk = float(np.sqrt(max(w @ cov_ann @ w, 0.0)))
    sharpe = (port_return - req.risk_free_rate) / port_risk if port_risk > 0 else 0.0

    risk_contributions: Optional[Dict[str, float]] = None
    try:
        rc = engine.get_risk_contributions(result.weights)
        risk_contributions = {k: float(v) for k, v in rc.items()}
    except Exception:  # noqa: BLE001 - optional metric; don't fail the optimization
        risk_contributions = None

    return OptimizeResult(
        weights={a: float(result.weights.get(a, 0.0)) for a in assets},
        expected_return_annual=port_return,
        expected_risk_annual=port_risk,
        sharpe_ratio=sharpe,
        objective_value=float(result.objective_value),
        success=bool(result.success),
        message=str(result.message),
        iterations=int(result.iterations),
        method=req.method.value,
        n_observations=n_obs,
        n_assets=len(assets),
        periods_per_year=ppy,
        annualization=f"returns x {ppy}; covariance x {ppy}; risk-free {req.risk_free_rate}",
        risk_contributions=risk_contributions,
    )


@router.get("/methods", response_model=List[str])
async def list_methods(current_user=Depends(get_current_user)) -> List[str]:
    return [m.value for m in OptimizationMethod]
