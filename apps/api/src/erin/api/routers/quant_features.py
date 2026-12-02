"""30 quantitative-finance features.

Every feature computes on CALLER-SUPPLIED data with real numerics; nothing is
fabricated; simulation != prediction; not investment advice. Pure-numpy where
possible; reuses `erin.market_intel` libraries. Honest `422` on insufficient
or invalid data.
"""

from __future__ import annotations

import math
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from erin.api.routers.auth import get_current_user

router = APIRouter(tags=["quant"])

PPY = 252


def _arr(x: List[float], name: str, min_len: int = 1) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    if a.ndim != 1 or a.size < min_len:
        raise HTTPException(status_code=422, detail=f"`{name}` needs >= {min_len} numeric values.")
    if not np.isfinite(a).all():
        raise HTTPException(status_code=422, detail=f"`{name}` contains NaN/inf.")
    return a


def _matrix(x: List[List[float]], name: str, min_rows: int = 2) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    if a.ndim != 2 or a.shape[0] < min_rows or a.shape[1] < 1:
        raise HTTPException(status_code=422, detail=f"`{name}` must be periods x assets with >= {min_rows} rows.")
    if not np.isfinite(a).all():
        raise HTTPException(status_code=422, detail=f"`{name}` contains NaN/inf.")
    return a


# ============ returns / volatility ============
class ReturnsReq(BaseModel):
    prices: List[float]
    kind: str = "simple"  # simple | log


@router.post("/returns")
async def q_returns(req: ReturnsReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    p = _arr(req.prices, "prices", 2)
    if (p <= 0).any():
        raise HTTPException(status_code=422, detail="prices must be > 0.")
    rets = np.diff(p) / p[:-1] if req.kind.lower() == "simple" else np.diff(np.log(p))
    return {"kind": req.kind.lower(), "n": int(rets.size), "returns": rets.tolist(),
            "mean": float(rets.mean()), "std": float(rets.std())}


class SeriesReq(BaseModel):
    returns: List[float]
    window: int = 21
    periods_per_year: int = PPY


@router.post("/volatility/rolling")
async def q_rolling_vol(req: SeriesReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", req.window)
    roll = [float(np.std(r[i - req.window:i]) * math.sqrt(req.periods_per_year)) for i in range(req.window, r.size + 1)]
    return {"window": req.window, "periods_per_year": req.periods_per_year, "rolling_vol_annualized": roll, "n": len(roll)}


class EwmaReq(BaseModel):
    returns: List[float]
    lambda_: float = Field(0.94, alias="lambda", gt=0, lt=1)
    periods_per_year: int = PPY


@router.post("/volatility/ewma")
async def q_ewma_vol(req: EwmaReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 2)
    var = float(np.var(r[:10])) if r.size >= 10 else float(r[0] ** 2)
    series = []
    lam = req.lambda_
    for x in r:
        var = lam * var + (1 - lam) * float(x) ** 2
        series.append(math.sqrt(var) * math.sqrt(req.periods_per_year))
    return {"lambda": lam, "periods_per_year": req.periods_per_year, "ewma_vol_annualized": series,
            "latest": series[-1], "note": "RiskMetrics-style EWMA; not investment advice."}


@router.post("/volatility/garch")
async def q_garch(req: SeriesReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.quant.distributions import GARCHModel
    r = _arr(req.returns, "returns", 30)
    try:
        out = GARCHModel().fit(r)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=f"GARCH fit failed: {exc}") from exc
    return {"model": "GARCH(1,1)", **out, "note": "Fitted to supplied returns; not investment advice."}


@router.post("/volatility/realized")
async def q_realized_vol(req: SeriesReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 2)
    daily = float(r.std())
    return {"realized_vol_periodic": daily, "realized_vol_annualized": daily * math.sqrt(req.periods_per_year),
            "periods_per_year": req.periods_per_year, "n": int(r.size)}


# ============ risk-adjusted ratios / drawdown ============
class RatioReq(BaseModel):
    returns: List[float]
    risk_free_rate: float = 0.0  # per-period, or annualized -> we treat per-period; document
    periods_per_year: int = PPY
    mar: float = 0.0  # minimum acceptable return for Sortino (per-period)


@router.post("/ratios/sharpe")
async def q_sharpe(req: RatioReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 2)
    excess = r - req.risk_free_rate / req.periods_per_year
    std = excess.std()
    sharpe = float(excess.mean() / std * math.sqrt(req.periods_per_year)) if std > 0 else 0.0
    return {"sharpe_ratio": sharpe, "annualized_return": float(r.mean() * req.periods_per_year),
            "annualized_vol": float(r.std() * math.sqrt(req.periods_per_year))}


@router.post("/ratios/sortino")
async def q_sortino(req: RatioReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 2)
    target = req.mar / req.periods_per_year
    excess = r - target
    downside = excess[excess < 0]
    dd = float(np.sqrt((downside ** 2).mean())) if downside.size else 0.0
    sortino = float(excess.mean() / dd * math.sqrt(req.periods_per_year)) if dd > 0 else 0.0
    return {"sortino_ratio": sortino, "downside_deviation_annualized": dd * math.sqrt(req.periods_per_year)}


class CalmarReq(BaseModel):
    returns: List[float]
    periods_per_year: int = PPY


@router.post("/ratios/calmar")
async def q_calmar(req: CalmarReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 2)
    equity = np.cumprod(1 + r)
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / peak
    max_dd = float(dd.min())
    ann_ret = float(r.mean() * req.periods_per_year)
    calmar = ann_ret / abs(max_dd) if max_dd < 0 else 0.0
    return {"calmar_ratio": calmar, "annualized_return": ann_ret, "max_drawdown": max_dd}


@router.post("/ratios/omega")
async def q_omega(req: RatioReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 2)
    threshold = req.mar / req.periods_per_year
    gains = r[r > threshold] - threshold
    losses = threshold - r[r <= threshold]
    num = float(gains.sum()); den = float(losses.sum())
    return {"omega_ratio": (num / den) if den > 0 else float("inf"), "threshold": threshold}


class DrawdownReq(BaseModel):
    returns: List[float]


@router.post("/drawdown")
async def q_drawdown(req: DrawdownReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 1)
    equity = np.cumprod(1 + r)
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / peak
    return {"max_drawdown": float(dd.min()), "current_drawdown": float(dd[-1]),
            "drawdown_series": dd.tolist(), "equity_curve": equity.tolist()}


@router.post("/tail-risk")
async def q_tail_risk(req: DrawdownReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    r = _arr(req.returns, "returns", 30)
    var95 = float(np.percentile(r, 5)); var99 = float(np.percentile(r, 1))
    es95 = float(r[r <= var95].mean()) if (r <= var95).any() else var95
    return {"historical_var_95_periodic": var95, "historical_var_99_periodic": var99,
            "expected_shortfall_95_periodic": es95, "worst_period": float(r.min()), "best_period": float(r.max()),
            "note": "Empirical tail; not investment advice."}


# ============ factor / CAPM / correlation ============
class BetaReq(BaseModel):
    asset_returns: List[float]
    market_returns: List[float]


@router.post("/beta")
async def q_beta(req: BetaReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    a = _arr(req.asset_returns, "asset_returns", 2); m = _arr(req.market_returns, "market_returns", 2)
    n = min(a.size, m.size); a = a[:n]; m = m[:n]
    var_m = float(m.var())
    beta = float(np.cov(a, m, ddof=1)[0, 1] / var_m) if var_m > 0 else 0.0
    return {"beta": beta, "n": n}


@router.post("/alpha")
async def q_alpha(req: BetaReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    a = _arr(req.asset_returns, "asset_returns", 2); m = _arr(req.market_returns, "market_returns", 2)
    n = min(a.size, m.size); a = a[:n]; m = m[:n]
    var_m = float(m.var()); beta = float(np.cov(a, m, ddof=1)[0, 1] / var_m) if var_m > 0 else 0.0
    alpha = float(a.mean() - beta * m.mean())
    return {"alpha_periodic": alpha, "alpha_annualized": alpha * PPY, "beta": beta, "n": n}


class CapmReq(BaseModel):
    risk_free_rate: float
    market_return: float
    beta: float


@router.post("/capm")
async def q_capm(req: CapmReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    expected = req.risk_free_rate + req.beta * (req.market_return - req.risk_free_rate)
    return {"expected_return": expected, "risk_free_rate": req.risk_free_rate,
            "market_return": req.market_return, "beta": req.beta,
            "equity_risk_premium": req.market_return - req.risk_free_rate, "note": "CAPM; not advice."}


class ActiveReq(BaseModel):
    asset_returns: List[float]
    benchmark_returns: List[float]
    periods_per_year: int = PPY


@router.post("/tracking-error")
async def q_tracking_error(req: ActiveReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    a = _arr(req.asset_returns, "asset_returns", 2); b = _arr(req.benchmark_returns, "benchmark_returns", 2)
    n = min(a.size, b.size); active = a[:n] - b[:n]
    te = float(active.std() * math.sqrt(req.periods_per_year))
    return {"tracking_error_annualized": te, "active_return_annualized": float(active.mean() * req.periods_per_year)}


@router.post("/information-ratio")
async def q_information_ratio(req: ActiveReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    a = _arr(req.asset_returns, "asset_returns", 2); b = _arr(req.benchmark_returns, "benchmark_returns", 2)
    n = min(a.size, b.size); active = a[:n] - b[:n]
    te = active.std(); ir = float(active.mean() / te * math.sqrt(req.periods_per_year)) if te > 0 else 0.0
    return {"information_ratio": ir, "tracking_error_annualized": float(te * math.sqrt(req.periods_per_year))}


class MatrixReq(BaseModel):
    returns_matrix: List[List[float]]  # periods x assets


@router.post("/correlation")
async def q_correlation(req: MatrixReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    R = _matrix(req.returns_matrix, "returns_matrix", 2)
    C = np.corrcoef(R, rowvar=False)
    return {"n_assets": int(R.shape[1]), "correlation": C.tolist()}


@router.post("/covariance")
async def q_covariance(req: MatrixReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    R = _matrix(req.returns_matrix, "returns_matrix", 2)
    C = np.cov(R, rowvar=False)
    return {"n_assets": int(R.shape[1]), "covariance": np.asarray(C).tolist()}


# ============ portfolio ============
class PortfolioMetricsReq(BaseModel):
    weights: List[float]
    returns_matrix: List[List[float]]
    periods_per_year: int = PPY


@router.post("/portfolio/metrics")
async def q_portfolio_metrics(req: PortfolioMetricsReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    R = _matrix(req.returns_matrix, "returns_matrix", 2)
    w = _arr(req.weights, "weights", 1)
    if w.size != R.shape[1]:
        raise HTTPException(status_code=422, detail="weights length must equal number of assets.")
    port = R @ w
    cov = np.cov(R, rowvar=False) * req.periods_per_year
    mu = R.mean(axis=0) * req.periods_per_year
    exp_ret = float(w @ mu); risk = float(math.sqrt(max(w @ cov @ w, 0.0)))
    return {"expected_return_annual": exp_ret, "expected_risk_annual": risk,
            "portfolio_periodic_mean": float(port.mean()), "portfolio_periodic_std": float(port.std()),
            "sum_weights": float(w.sum()), "note": "Annualized; not investment advice."}


class EfficientFrontierReq(BaseModel):
    assets: List[str]
    returns_matrix: List[List[float]]
    n_points: int = 20
    risk_free_rate: float = 0.02
    periods_per_year: int = PPY


@router.post("/efficient-frontier")
async def q_efficient_frontier(req: EfficientFrontierReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.quant.optimization import OptimizationEngine, OptimizationConfig, OptimizationMethod
    R = _matrix(req.returns_matrix, "returns_matrix", 2)
    if len(req.assets) != R.shape[1]:
        raise HTTPException(status_code=422, detail="assets length must equal number of columns.")
    ppy = req.periods_per_year
    cov_ann = np.cov(R, rowvar=False) * ppy
    eng = OptimizationEngine(); eng.set_data(R.copy(), list(req.assets), cov_matrix=np.asarray(cov_ann, float))
    try:
        results = eng.efficient_frontier(n_points=req.n_points, risk_free=req.risk_free_rate)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"frontier failed: {exc}") from exc
    pts = [{"expected_return": r.expected_return, "expected_risk": r.expected_risk, "sharpe_ratio": r.sharpe_ratio,
            "weights": r.weights} for r in results]
    return {"n_points": len(pts), "frontier": pts, "note": "Mean-variance efficient frontier on supplied returns; not advice."}


class KellyReq(BaseModel):
    win_prob: Optional[float] = None
    win_loss_ratio: Optional[float] = None
    returns: Optional[List[float]] = None


@router.post("/kelly")
async def q_kelly(req: KellyReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    if req.returns is not None:
        r = _arr(req.returns, "returns", 10)
        mean = float(r.mean()); var = float(r.var())
        full_kelly = (mean / var) if var > 0 else 0.0
        return {"kelly_fraction": full_kelly, "half_kelly": full_kelly / 2, "quarter_kelly": full_kelly / 4,
                "mode": "from_returns", "note": "Kelly is aggressive; half/quarter common; not advice."}
    if req.win_prob is None or req.win_loss_ratio is None:
        raise HTTPException(status_code=422, detail="provide win_prob + win_loss_ratio OR returns.")
    p = req.win_prob; b = req.win_loss_ratio
    kelly = p - (1 - p) / b if b > 0 else 0.0
    return {"kelly_fraction": kelly, "half_kelly": kelly / 2, "quarter_kelly": kelly / 4, "mode": "binary", "note": "Not advice."}


# ============ fixed income ============
class BondReq(BaseModel):
    coupon_rate: float = 0.05
    coupon_frequency: str = "SEMI_ANNUAL"
    face_value: float = 100.0
    maturity_date: str  # ISO
    issue_date: Optional[str] = None
    settlement_date: Optional[str] = None
    day_count: str = "ACT_ACT"
    yield_rate: Optional[float] = None
    price: Optional[float] = None
    redemption_value: Optional[float] = None


def _bond(req: BondReq):
    from erin.market_intel.fixed_income.analytics import Bond, CouponFrequency, DayCountConvention
    try:
        cf = CouponFrequency(req.coupon_frequency.upper())
    except ValueError:
        cf = CouponFrequency.SEMI_ANNUAL
    try:
        dc = DayCountConvention(req.day_count)
    except ValueError:
        dc = DayCountConvention.ACT_ACT
    issue = date.fromisoformat(req.issue_date) if req.issue_date else date.today()
    mat = date.fromisoformat(req.maturity_date[:10])
    return Bond(
        coupon_rate=Decimal(str(req.coupon_rate)), coupon_frequency=cf, day_count=dc,
        issue_date=issue, maturity_date=mat, face_value=Decimal(str(req.face_value)),
        redemption_value=Decimal(str(req.redemption_value if req.redemption_value is not None else req.face_value)),
    ), issue


def _settle(req: BondReq):
    return date.fromisoformat(req.settlement_date[:10]) if req.settlement_date else date.today()


@router.post("/fixed-income/bond/price")
async def q_bond_price(req: BondReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.fixed_income.analytics import BondPricer
    if req.yield_rate is None:
        raise HTTPException(status_code=422, detail="yield_rate required.")
    bond, _ = _bond(req); settle = _settle(req)
    dirty, clean = BondPricer().price_from_yield(bond, Decimal(str(req.yield_rate)), settle, clean=True)
    return {"dirty_price": float(dirty), "clean_price": float(clean), "settlement_date": settle.isoformat(),
            "note": "Model price from supplied terms; not a quote."}


@router.post("/fixed-income/bond/yield")
async def q_bond_yield(req: BondReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.fixed_income.analytics import BondPricer
    if req.price is None:
        raise HTTPException(status_code=422, detail="price required.")
    bond, _ = _bond(req); settle = _settle(req)
    try:
        y = BondPricer().yield_from_price(bond, Decimal(str(req.price)), settle, clean=True)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"yield_to_maturity": float(y), "price": req.price, "settlement_date": settle.isoformat()}


@router.post("/fixed-income/bond/analytics")
async def q_bond_analytics(req: BondReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.fixed_income.analytics import BondPricer
    if req.yield_rate is None:
        raise HTTPException(status_code=422, detail="yield_rate required.")
    bond, _ = _bond(req); settle = _settle(req); pricer = BondPricer()
    y = Decimal(str(req.yield_rate))
    dirty, clean = pricer.price_from_yield(bond, y, settle, clean=True)
    return {
        "clean_price": float(clean), "dirty_price": float(dirty),
        "modified_duration": float(pricer.duration(bond, y, settle, modified=True)),
        "macaulay_duration": float(pricer.duration(bond, y, settle, modified=False)),
        "convexity": float(pricer.convexity(bond, y, settle)),
        "dv01": float(pricer.dv01(bond, y, settle)),
        "note": "key-rate-duration not implemented; model values; not a quote; not advice.",
    }


# ============ factor / regression / time series / backtest ============
class RollingRegressionReq(BaseModel):
    asset_returns: List[float]
    factors: Dict[str, List[float]]
    window: int = 60
    min_periods: int = 30


@router.post("/factor-model/rolling")
async def q_rolling_regression(req: RollingRegressionReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from erin.market_intel.quant.factor_models import FactorModelEngine, FactorModelConfig, FactorModelType
    y = _arr(req.asset_returns, "asset_returns", req.window + 1)
    fdata = {k: _arr(v, k, req.window + 1) for k, v in req.factors.items()}
    eng = FactorModelEngine(); eng.set_factor_data(fdata)
    res = eng.run_rolling_regression(y, window=req.window, factor_names=list(fdata.keys()),
                                     config=FactorModelConfig(model_type=FactorModelType.CUSTOM), min_periods=req.min_periods)
    return {"window": req.window, "n_windows": len(res), "rolling": res}


class RegressionReq(BaseModel):
    x: List[float]
    y: List[float]


@router.post("/regression")
async def q_regression(req: RegressionReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    from scipy import stats
    x = _arr(req.x, "x", 2); y = _arr(req.y, "y", 2)
    n = min(x.size, y.size); x = x[:n]; y = y[:n]
    res = stats.linregress(x, y)
    return {"slope": float(res.slope), "intercept": float(res.intercept), "r_value": float(res.rvalue),
            "r_squared": float(res.rvalue ** 2), "p_value": float(res.pvalue), "std_err": float(res.stderr), "n": n}


@router.post("/stationarity")
async def q_stationarity(req: DrawdownReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    """Augmented Dickey-Fuller test (statsmodels)."""
    r = _arr(req.returns, "returns", 10)
    try:
        from statsmodels.tsa.stattools import adfuller
        out = adfuller(r, autolag="AIC")
    except ImportError as exc:  # pragma: no cover
        raise HTTPException(status_code=503, detail="statsmodels required.") from exc
    stat, pval, usedlag, nobs, crit, _ = out
    return {"adf_statistic": float(stat), "p_value": float(pval), "used_lag": int(usedlag), "n_observations": int(nobs),
            "critical_values": {k: float(v) for k, v in crit.items()}, "stationary_5pct": bool(pval < 0.05),
            "note": "ADF null = unit root (non-stationary)."}


class BacktestReq(BaseModel):
    prices: List[float]
    signal: Optional[List[float]] = None  # 1=long,0=flat,-1=short; aligned to prices; if None -> buy & hold
    periods_per_year: int = PPY


@router.post("/backtest")
async def q_backtest(req: BacktestReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    """Simple vectorized backtest on a single asset. No transaction costs unless added; honest."""
    p = _arr(req.prices, "prices", 3)
    if (p <= 0).any():
        raise HTTPException(status_code=422, detail="prices must be > 0.")
    rets = np.diff(p) / p[:-1]
    if req.signal is None:
        pos = np.ones(rets.size)
    else:
        s = _arr(req.signal, "signal", rets.size + 1)
        pos = s[:rets.size]  # signal at t applied to return t->t+1 (no look-ahead if signal[t] known at t)
    strat = pos * rets
    equity = np.cumprod(1 + strat)
    bh_equity = np.cumprod(1 + rets)
    total = float(equity[-1] - 1) if equity.size else 0.0
    bh_total = float(bh_equity[-1] - 1) if bh_equity.size else 0.0
    peak = np.maximum.accumulate(equity); dd = (equity - peak) / peak
    vol = float(strat.std() * math.sqrt(req.periods_per_year))
    sharpe = float(strat.mean() / strat.std() * math.sqrt(req.periods_per_year)) if strat.std() > 0 else 0.0
    return {"total_return": total, "buy_and_hold_return": bh_total, "sharpe_ratio": sharpe,
            "vol_annualized": vol, "max_drawdown": float(dd.min()), "n_periods": int(rets.size),
            "equity_curve": equity.tolist(), "note": "Vectorized; no transaction costs; no look-ahead on signal; not advice."}


class RebalanceReq(BaseModel):
    current_weights: Dict[str, float]
    target_weights: Dict[str, float]
    portfolio_value: float = Field(..., gt=0)


@router.post("/rebalance")
async def q_rebalance(req: RebalanceReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    keys = set(req.current_weights) | set(req.target_weights)
    trades = {}
    for k in keys:
        cur = req.current_weights.get(k, 0.0); tgt = req.target_weights.get(k, 0.0)
        trades[k] = {"weight_change": tgt - cur, "trade_value": (tgt - cur) * req.portfolio_value}
    turnover = sum(abs(v["weight_change"]) for v in trades.values()) / 2.0
    return {"trades": trades, "turnover": turnover, "portfolio_value": req.portfolio_value, "note": "Not advice."}


# ============ 30th feature: Hurst exponent ============
@router.post("/hurst")
async def q_hurst(req: DrawdownReq, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    """Hurst exponent via rescaled-range (R/S) on a series. H=0.5 random; >0.5 trending; <0.5 mean-reverting."""
    x = _arr(req.returns, "returns", 20)
    n = x.size
    lags = [k for k in [8, 16, 32, 64, 128, 256] if k < n // 2] or [max(4, n // 4)]
    rs_vals = []
    for k in lags:
        rs_k = []
        for start in range(0, n - k + 1, k):
            chunk = x[start:start + k]
            dev = chunk - chunk.mean()
            cum = np.cumsum(dev)
            r_range = cum.max() - cum.min()
            s_std = chunk.std()
            if s_std > 0 and r_range > 0:
                rs_k.append(r_range / s_std)
        if rs_k:
            rs_vals.append((math.log(k), math.log(float(np.mean(rs_k)))))
    if len(rs_vals) < 2:
        raise HTTPException(status_code=422, detail="insufficient data for Hurst estimate.")
    xs = np.array([a for a, _ in rs_vals])
    ys = np.array([b for _, b in rs_vals])
    hurst = float(np.polyfit(xs, ys, 1)[0])
    regime = "trending/persistent" if hurst > 0.55 else "mean-reverting/anti-persistent" if hurst < 0.45 else "random walk"
    return {"hurst_exponent": hurst, "regime": regime, "n": n, "note": "R/S estimate; sample-size sensitive; not advice."}
