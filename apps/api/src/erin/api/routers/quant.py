"""Quantitative finance API: Monte Carlo, option pricing, factor models, distributions.

Honest contract:
  * Pure deterministic/numeric computation on CALLER-SUPPLIED inputs. No market
    data is injected; no results are fabricated.
  * Monte Carlo is SIMULATION, not a prediction; `seed` makes it reproducible;
    standard errors / confidence intervals are surfaced where available.
  * Not investment advice.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from erin.api.routers.auth import get_current_user
from erin.market_intel.quant.distributions import DistributionEngine, DistributionType
from erin.market_intel.quant.factor_models import (
    FactorModelConfig,
    FactorModelEngine,
    FactorModelType,
    RegressionMethod,
)
from erin.market_intel.quant.monte_carlo import MonteCarloEngine, MonteCarloModel
from erin.market_intel.derivatives.analytics import (
    BinomialTree,
    BlackScholesMerton,
    OptionType,
)

router = APIRouter(tags=["quant"])


# ---------------- Monte Carlo ----------------
class MonteCarloRequest(BaseModel):
    model: MonteCarloModel = MonteCarloModel.GBM
    S0: float = Field(..., gt=0, description="Initial spot/price.")
    mu: float = Field(0.0, description="Drift (annualized).")
    sigma: float = Field(..., ge=0, description="Volatility (annualized).")
    time_horizon: float = Field(1.0, gt=0, description="Years.")
    n_steps: int = Field(252, ge=1, le=10000)
    n_paths: int = Field(10000, ge=1, le=1_000_000)
    seed: Optional[int] = None
    antithetic: bool = True
    model_params: Dict[str, float] = Field(default_factory=dict)
    sample_paths: int = Field(0, ge=0, le=50, description="Return this many example paths.")


@router.post("/monte-carlo")
async def monte_carlo(req: MonteCarloRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    engine = MonteCarloEngine()
    params: Dict[str, float] = {"S0": req.S0, "mu": req.mu, "sigma": req.sigma, **req.model_params}
    from erin.market_intel.quant.monte_carlo import MCConfig

    config = MCConfig(
        model=req.model, n_paths=req.n_paths, n_steps=req.n_steps,
        time_horizon=req.time_horizon, seed=req.seed, antithetic=req.antithetic, params=params,
    )
    try:
        result = engine.run(config)
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"simulation failed: {exc}") from exc

    paths = np.asarray(result.paths, dtype=float)
    final = paths[:, -1] if paths.ndim >= 2 else paths.reshape(-1)
    terminal_returns = final / req.S0 - 1.0
    pct = [1, 5, 10, 25, 50, 75, 90, 95, 99]
    out: Dict[str, Any] = {
        "model": req.model.value,
        "is_simulation": True,
        "seed": req.seed,
        "n_paths": int(paths.shape[0]) if paths.ndim >= 1 else req.n_paths,
        "n_steps": req.n_steps,
        "time_horizon": req.time_horizon,
        "S0": req.S0,
        "runtime_seconds": result.runtime_seconds,
        "terminal_price": {
            "mean": float(final.mean()),
            "std": float(final.std()),
            "percentiles": {str(p): float(np.percentile(final, p)) for p in pct},
        },
        "terminal_return": {
            "mean": float(terminal_returns.mean()),
            "std": float(terminal_returns.std()),
            "percentiles": {str(p): float(np.percentile(terminal_returns, p)) for p in pct},
        },
        "note": "Monte Carlo SIMULATION from supplied params; not a prediction; not investment advice.",
    }
    if req.sample_paths > 0:
        n = min(req.sample_paths, paths.shape[0])
        out["sample_paths"] = [[float(x) for x in paths[i].tolist()] for i in range(n)]
    return out


# ---------------- Options ----------------
class OptionPriceRequest(BaseModel):
    option_type: str = Field("call", description="call|put")
    S: float = Field(..., gt=0, description="Spot.")
    K: float = Field(..., gt=0, description="Strike.")
    T: float = Field(..., ge=0, description="Time to expiry (years).")
    r: float = Field(..., description="Risk-free rate.")
    q: float = Field(0.0, description="Dividend yield.")
    sigma: float = Field(..., ge=0, description="Volatility.")
    model: str = Field("BSM", description="BSM|BINOMIAL|MC")
    binomial_steps: int = Field(200, ge=1, le=5000)
    mc_paths: int = Field(50000, ge=1000, le=1_000_000)
    market_price_for_iv: Optional[float] = Field(None, description="Solve implied vol from this observed market price.")


@router.post("/options/price")
async def price_option(req: OptionPriceRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    ot = OptionType.CALL if req.option_type.lower() == "call" else OptionType.PUT
    S, K, T = Decimal(str(req.S)), Decimal(str(req.K)), Decimal(str(req.T))
    r, q, sigma = Decimal(str(req.r)), Decimal(str(req.q)), Decimal(str(req.sigma))

    bsm_price = BlackScholesMerton.price(ot, S, K, T, r, q, sigma)
    greeks = BlackScholesMerton.greeks(ot, S, K, T, r, q, sigma)
    model = req.model.upper()
    if model == "BSM":
        price = float(bsm_price)
    elif model == "BINOMIAL":
        bin_price, _bin_greeks = BinomialTree.price(ot, S, K, T, r, q, sigma, steps=req.binomial_steps)
        price = float(bin_price)
    elif model == "MC":
        mc = MonteCarloEngine()
        res = mc.price_european_option(
            S0=req.S, K=req.K, T=req.T, r=req.r, sigma=req.sigma,
            option_type="call" if ot == OptionType.CALL else "put",
            n_paths=req.mc_paths,
        )
        price = float(res["price"])
    else:
        raise HTTPException(status_code=422, detail=f"Unknown model '{req.model}'.")

    out: Dict[str, Any] = {
        "model": model, "option_type": ot.value, "S": req.S, "K": req.K, "T": req.T,
        "r": req.r, "q": req.q, "sigma": req.sigma, "price": price,
        "bsm_price": float(bsm_price),
        "greeks": {k: float(v) for k, v in greeks.to_dict().items()},
        "note": "Model price from supplied inputs; not investment advice; not a quote.",
    }
    # implied vol helper: solve sigma from an observed market price
    if req.market_price_for_iv is not None:
        try:
            iv = BlackScholesMerton.implied_vol(ot, Decimal(str(req.market_price_for_iv)), S, K, T, r, q)
            out["implied_vol_solved"] = float(iv)
        except Exception as exc:  # noqa: BLE001
            out["implied_vol_error"] = str(exc)
    return out


# ---------------- Factor models ----------------
class FactorModelRequest(BaseModel):
    asset_returns: List[float]
    factors: Dict[str, List[float]] = Field(..., description="factor name -> returns series.")
    method: str = Field("OLS", description="OLS|WLS|ROBUST")
    include_intercept: bool = True
    standardize: bool = False
    model_type: str = "CUSTOM"


@router.post("/factor-model")
async def factor_model(req: FactorModelRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    if not req.factors:
        raise HTTPException(status_code=422, detail="at least one factor required.")
    y = np.asarray(req.asset_returns, dtype=float)
    factor_data = {k: np.asarray(v, dtype=float) for k, v in req.factors.items()}
    try:
        method = RegressionMethod(req.method.upper())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"unknown method '{req.method}'.") from exc
    try:
        mt = FactorModelType(req.model_type.upper())
    except ValueError:
        mt = FactorModelType.CUSTOM

    eng = FactorModelEngine()
    eng.set_factor_data(factor_data)
    cfg = FactorModelConfig(
        model_type=mt, regression_method=method,
        include_intercept=req.include_intercept, standardize=req.standardize,
    )
    try:
        res = eng.run_regression(y, list(factor_data.keys()), cfg)
    except (ValueError, np.linalg.LinAlgError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"regression failed: {exc}") from exc
    return {
        "model_type": res.model_type.value, "method": method.value,
        "alpha": res.alpha, "alpha_t_stat": res.alpha_t_stat, "alpha_p_value": res.alpha_p_value,
        "betas": res.betas, "beta_t_stats": res.beta_t_stats, "beta_p_values": res.beta_p_values,
        "r_squared": res.r_squared, "adj_r_squared": res.adj_r_squared,
        "f_statistic": res.f_statistic, "f_p_value": res.f_p_value,
        "n_observations": res.n_observations, "n_factors": res.n_factors,
        "note": "OLS/WLS/robust regression on supplied data; not investment advice.",
    }


# ---------------- Distributions ----------------
class DistributionFitRequest(BaseModel):
    data: List[float]
    dist_type: str = Field("NORMAL", description="NORMAL|LOG_NORMAL|STUDENT_T|SKEWED_T|NIG|VG|CGMY|...")
    params: Dict[str, float] = Field(default_factory=dict, description="known params for moments/pdf; not needed for fit.")


@router.post("/distribution/fit")
async def distribution_fit(req: DistributionFitRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    arr = np.asarray(req.data, dtype=float)
    if arr.size < 3:
        raise HTTPException(status_code=422, detail="need >=3 observations.")
    try:
        dt = DistributionType(req.dist_type.upper())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"unknown dist_type '{req.dist_type}'.") from exc
    eng = DistributionEngine()
    try:
        fit = eng.fit(arr, dt)
    except (ValueError, RuntimeError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"fit failed: {exc}") from exc
    return {
        "dist_type": fit.dist_type.value, "params": fit.params,
        "log_likelihood": fit.log_likelihood, "aic": fit.aic, "bic": fit.bic,
        "ks_statistic": fit.ks_statistic, "ks_p_value": fit.ks_p_value, "converged": fit.converged,
        "note": "Distribution fit to supplied data; not investment advice.",
    }


@router.get("/distributions", response_model=List[str])
async def list_distributions(current_user=Depends(get_current_user)) -> List[str]:
    return [d.value for d in DistributionType]


# ---------------- Exotic options (Monte Carlo) ----------------
class ExoticOptionRequest(BaseModel):
    kind: str = Field("asian", description="asian|barrier|american|european")
    S0: float = Field(..., gt=0)
    K: float = Field(..., gt=0)
    T: float = Field(..., gt=0)
    r: float = 0.0
    sigma: float = Field(..., ge=0)
    option_type: str = "call"
    n_paths: int = Field(50000, ge=1000, le=1_000_000)
    n_steps: int = Field(252, ge=1, le=10000)
    # asian
    average_type: str = "arithmetic"  # arithmetic|geometric
    # barrier
    barrier: Optional[float] = None
    barrier_type: str = "up-and-out"  # up-and-out|down-and-out|up-and-in|down-and-in
    # american
    regression_degree: int = 3


@router.post("/options/exotic")
async def exotic_option(req: ExoticOptionRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    """Monte Carlo exotic option pricing. Simulation; not a quote; not advice."""
    mc = MonteCarloEngine()
    kind = req.kind.lower()
    try:
        if kind == "european":
            res = mc.price_european_option(req.S0, req.K, req.T, req.r, req.sigma, req.option_type, req.n_paths, req.n_steps)
        elif kind == "asian":
            res = mc.price_asian_option(req.S0, req.K, req.T, req.r, req.sigma, req.option_type, req.average_type, req.n_paths, req.n_steps)
        elif kind == "barrier":
            if req.barrier is None:
                raise HTTPException(status_code=422, detail="barrier required for barrier option.")
            res = mc.price_barrier_option(req.S0, req.K, req.T, req.r, req.sigma, req.barrier, req.barrier_type, req.option_type, req.n_paths, req.n_steps)
        elif kind == "american":
            res = mc.price_american_option(req.S0, req.K, req.T, req.r, req.sigma, req.option_type, req.n_paths, req.n_steps, req.regression_degree)
        else:
            raise HTTPException(status_code=422, detail=f"unknown kind '{req.kind}'.")
    except (ValueError, TypeError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=f"pricing failed: {exc}") from exc
    return {"kind": kind, "is_simulation": True, **res, "note": "Monte Carlo estimate; std_error/CI surfaced; not a quote; not advice."}


# ---------------- PCA factor model ----------------
class PCARequest(BaseModel):
    returns: List[List[float]] = Field(..., description="periods x assets returns matrix.")
    n_components: int = Field(5, ge=1, le=100)


@router.post("/factor-model/pca")
async def pca_factor_model(req: PCARequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.quant.factor_models import PCAFactorModel
    R = np.asarray(req.returns, dtype=float)
    if R.ndim != 2 or R.shape[0] < 2 or R.shape[1] < 1:
        raise HTTPException(status_code=422, detail="returns must be periods x assets with >=2 periods.")
    if not np.isfinite(R).all():
        raise HTTPException(status_code=422, detail="returns contain NaN/inf.")
    k = min(req.n_components, R.shape[0], R.shape[1])
    model = PCAFactorModel(n_components=k).fit(R)
    return {
        "n_components": k, "n_observations": int(R.shape[0]), "n_assets": int(R.shape[1]),
        "components": np.asarray(model.components_).tolist(),
        "explained_variance": np.asarray(model.explained_variance_).tolist(),
        "explained_variance_ratio": np.asarray(model.explained_variance_ratio_).tolist(),
        "mean": np.asarray(model.mean_).tolist(),
        "note": "PCA on supplied returns; signs of components are arbitrary; not investment advice.",
    }


# ---------------- Component VaR ----------------
class ComponentVarRequest(BaseModel):
    returns_matrix: List[List[float]] = Field(..., description="n_obs x n_assets.")
    weights: List[float]
    portfolio_value: float = Field(..., gt=0)
    method: str = "HISTORICAL"
    confidence_level: float = Field(0.95, gt=0, lt=1)
    horizon_days: int = Field(1, ge=1)
    n_simulations: int = Field(10000, ge=1000, le=1_000_000)


@router.post("/var/component")
async def component_var(req: ComponentVarRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.risk.var_engine import VaRConfig, VaREngine, VaRMethod
    R = np.asarray(req.returns_matrix, dtype=float)
    w = np.asarray(req.weights, dtype=float)
    if R.ndim != 2 or R.shape[1] != len(req.weights):
        raise HTTPException(status_code=422, detail=f"returns_matrix must be n_obs x {len(req.weights)}.")
    if R.shape[0] < 30:
        raise HTTPException(status_code=422, detail="need >=30 observations.")
    if not np.isfinite(R).all():
        raise HTTPException(status_code=422, detail="returns contain NaN/inf.")
    try:
        method = VaRMethod(req.method.upper())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"unknown method '{req.method}'.") from exc
    cfg = VaRConfig(method=method, confidence_level=Decimal(str(req.confidence_level)), horizon_days=req.horizon_days, n_simulations=req.n_simulations)
    try:
        port_var, port_es, comp, marg = VaREngine().calculate_component_var(R, w, Decimal(str(req.portfolio_value)), cfg)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    names = [f"asset_{i}" for i in range(R.shape[1])]
    return {
        "portfolio_var": float(port_var), "portfolio_es": float(port_es) if port_es is not None else None,
        "component_var": {names[int(k)]: float(v) for k, v in comp.items()},
        "marginal_var": {names[int(k)]: float(v) for k, v in marg.items()},
        "weights": req.weights, "note": "Component/marginal VaR on supplied returns; not advice.",
    }


# ---------------- VaR backtest ----------------
class VarBacktestRequest(BaseModel):
    returns: List[float]
    portfolio_value: float = Field(..., gt=0)
    method: str = "HISTORICAL"
    confidence_level: float = Field(0.95, gt=0, lt=1)
    horizon_days: int = Field(1, ge=1)
    lookback_days: int = Field(252, ge=30)
    test_start: int = Field(252, ge=30)


@router.post("/var/backtest")
async def var_backtest(req: VarBacktestRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.risk.var_engine import VaRConfig, VaREngine, VaRMethod
    arr = np.asarray(req.returns, dtype=float)
    if arr.size < req.test_start + 10:
        raise HTTPException(status_code=422, detail="Insufficient data for backtest (need >= test_start + 10).")
    try:
        method = VaRMethod(req.method.upper())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"unknown method '{req.method}'.") from exc
    cfg = VaRConfig(method=method, confidence_level=Decimal(str(req.confidence_level)), horizon_days=req.horizon_days, lookback_days=req.lookback_days)
    try:
        res = VaREngine().run_backtest(arr, Decimal(str(req.portfolio_value)), cfg, test_start=req.test_start)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "portfolio_id": res.portfolio_id, "method": res.method.value,
        "confidence_level": float(res.confidence_level),
        "n_observations": res.n_observations, "n_exceptions": res.n_exceptions,
        "exception_rate": float(res.exception_rate),
        "kupiec_lr_stat": float(res.kupiec_lr_stat), "kupiec_p_value": float(res.kupiec_p_value), "kupiec_reject": bool(res.kupiec_reject),
        "christoffersen_lr_stat": float(res.christoffersen_lr_stat), "christoffersen_p_value": float(res.christoffersen_p_value), "christoffersen_reject": bool(res.christoffersen_reject),
        "basel_zone": res.basel_zone, "exception_magnitudes": res.exception_magnitudes,
        "note": "Backtest on supplied returns; exception_dates are placeholders in source; not advice.",
    }


# ---------------- Stress testing ----------------
class StressTestRequest(BaseModel):
    portfolio_weights: Dict[str, float]
    portfolio_value: float = Field(..., gt=0)
    portfolio_returns: Dict[str, List[float]] = Field(default_factory=dict, description="asset -> returns (optional; scenario shocks drive result).")
    scenario_name: Optional[str] = None
    all_scenarios: bool = True


@router.post("/stress-test")
async def stress_test(req: StressTestRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    """Stress test. HONEST: `StressTestingEngine` applies scenario DEFAULT shock to all weighted assets; not asset-class aware."""
    from erin.market_intel.risk.var_engine import StressTestingEngine
    import numpy as _np
    engine = StressTestingEngine()
    returns = {k: _np.asarray(v, dtype=float) for k, v in req.portfolio_returns.items()}
    pv = Decimal(str(req.portfolio_value))
    try:
        if req.all_scenarios or not req.scenario_name:
            out = engine.run_all_scenarios(returns, req.portfolio_weights, pv)
            return {"mode": "all_scenarios", **out, "note": "Scenario shocks applied to all weighted assets (simplified); not advice."}
        return {"mode": "single", **engine.run_stress_test(returns, req.portfolio_weights, req.scenario_name, pv), "note": "Simplified shock; not advice."}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
