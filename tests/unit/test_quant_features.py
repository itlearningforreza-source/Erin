"""30 quant features: each returns real output on synthetic data; honest 422."""

import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

from erin.api.routers import quant_features
from erin.api.routers.auth import get_current_user


def _app():
    app = FastAPI(); app.include_router(quant_features.router, prefix="/api/v1/quant")
    app.dependency_overrides[get_current_user] = lambda: {"id": "t", "username": "t", "is_active": True}
    return TestClient(app)


def _series(n=300, seed=0, mu=0.0005, sig=0.01):
    rng = np.random.default_rng(seed)
    return rng.normal(mu, sig, n).tolist()


def _prices(n=300, seed=0):
    rng = np.random.default_rng(seed)
    return (100 * np.cumprod(1 + rng.normal(0.0005, 0.01, n))).tolist()


def test_01_returns():
    c = _app(); r = c.post("/api/v1/quant/returns", json={"prices": _prices(), "kind": "simple"})
    assert r.status_code == 200 and r.json()["n"] > 0


def test_02_rolling_vol():
    c = _app(); r = c.post("/api/v1/quant/volatility/rolling", json={"returns": _series(), "window": 21})
    assert r.status_code == 200 and r.json()["n"] > 0


def test_03_ewma_vol():
    c = _app(); r = c.post("/api/v1/quant/volatility/ewma", json={"returns": _series(), "lambda": 0.94})
    assert r.status_code == 200 and r.json()["latest"] > 0


def test_04_garch():
    c = _app(); r = c.post("/api/v1/quant/volatility/garch", json={"returns": _series(n=400)})
    assert r.status_code == 200 and r.json()["model"] == "GARCH(1,1)"


def test_05_realized_vol():
    c = _app(); r = c.post("/api/v1/quant/volatility/realized", json={"returns": _series()})
    assert r.status_code == 200 and r.json()["realized_vol_annualized"] > 0


def test_06_sharpe():
    c = _app(); r = c.post("/api/v1/quant/ratios/sharpe", json={"returns": _series()})
    assert r.status_code == 200 and "sharpe_ratio" in r.json()


def test_07_sortino():
    c = _app(); r = c.post("/api/v1/quant/ratios/sortino", json={"returns": _series()})
    assert r.status_code == 200 and "sortino_ratio" in r.json()


def test_08_calmar():
    c = _app(); r = c.post("/api/v1/quant/ratios/calmar", json={"returns": _series()})
    assert r.status_code == 200 and "calmar_ratio" in r.json()


def test_09_omega():
    c = _app(); r = c.post("/api/v1/quant/ratios/omega", json={"returns": _series()})
    assert r.status_code == 200 and "omega_ratio" in r.json()


def test_10_drawdown():
    c = _app(); r = c.post("/api/v1/quant/drawdown", json={"returns": _series()})
    assert r.status_code == 200 and r.json()["max_drawdown"] <= 0


def test_11_tail_risk():
    c = _app(); r = c.post("/api/v1/quant/tail-risk", json={"returns": _series(n=500)})
    assert r.status_code == 200 and "expected_shortfall_95_periodic" in r.json()


def test_12_beta():
    c = _app(); m = _series(seed=1); a = (np.array(m) * 1.2 + np.array(_series(seed=9)) * 0.1).tolist()
    r = c.post("/api/v1/quant/beta", json={"asset_returns": a, "market_returns": m})
    assert r.status_code == 200 and r.json()["beta"] > 0.5


def test_13_alpha():
    c = _app(); m = _series(seed=1); a = (np.array(m) * 1.1 + 0.0001).tolist()
    r = c.post("/api/v1/quant/alpha", json={"asset_returns": a, "market_returns": m})
    assert r.status_code == 200 and "alpha_annualized" in r.json()


def test_14_capm():
    c = _app(); r = c.post("/api/v1/quant/capm", json={"risk_free_rate": 0.03, "market_return": 0.10, "beta": 1.2})
    assert r.status_code == 200 and abs(r.json()["expected_return"] - 0.114) < 1e-9


def test_15_tracking_error():
    c = _app(); b = _series(seed=1); a = (np.array(b) + np.array(_series(seed=5)) * 0.1).tolist()
    r = c.post("/api/v1/quant/tracking-error", json={"asset_returns": a, "benchmark_returns": b})
    assert r.status_code == 200 and r.json()["tracking_error_annualized"] > 0


def test_16_information_ratio():
    c = _app(); b = _series(seed=1); a = (np.array(b) + 0.0002 + np.array(_series(seed=5)) * 0.05).tolist()
    r = c.post("/api/v1/quant/information-ratio", json={"asset_returns": a, "benchmark_returns": b})
    assert r.status_code == 200 and "information_ratio" in r.json()


def _matrix(n=200, k=3, seed=0):
    rng = np.random.default_rng(seed); return rng.normal(0.0005, 0.01, (n, k)).tolist()


def test_17_correlation():
    c = _app(); r = c.post("/api/v1/quant/correlation", json={"returns_matrix": _matrix()})
    assert r.status_code == 200 and len(r.json()["correlation"]) == 3


def test_18_covariance():
    c = _app(); r = c.post("/api/v1/quant/covariance", json={"returns_matrix": _matrix()})
    assert r.status_code == 200 and len(r.json()["covariance"]) == 3


def test_19_portfolio_metrics():
    c = _app(); r = c.post("/api/v1/quant/portfolio/metrics", json={"weights": [0.5, 0.3, 0.2], "returns_matrix": _matrix()})
    assert r.status_code == 200 and r.json()["expected_risk_annual"] > 0


def test_20_efficient_frontier():
    c = _app(); r = c.post("/api/v1/quant/efficient-frontier", json={"assets": ["A", "B", "C"], "returns_matrix": _matrix(), "n_points": 5})
    assert r.status_code == 200 and r.json()["n_points"] >= 1


def test_21_kelly():
    c = _app(); r = c.post("/api/v1/quant/kelly", json={"win_prob": 0.55, "win_loss_ratio": 1.5})
    assert r.status_code == 200 and r.json()["kelly_fraction"] > 0


def test_22_bond_price():
    c = _app(); r = c.post("/api/v1/quant/fixed-income/bond/price", json={"coupon_rate": 0.05, "coupon_frequency": "SEMI_ANNUAL", "face_value": 100, "maturity_date": "2034-01-01", "issue_date": "2024-01-01", "yield_rate": 0.05})
    assert r.status_code == 200, r.text
    assert abs(r.json()["clean_price"] - 100) < 2


def test_23_bond_yield():
    c = _app(); r = c.post("/api/v1/quant/fixed-income/bond/yield", json={"coupon_rate": 0.05, "face_value": 100, "maturity_date": "2034-01-01", "issue_date": "2024-01-01", "price": 100})
    assert r.status_code == 200 and abs(r.json()["yield_to_maturity"] - 0.05) < 0.01


def test_24_bond_analytics():
    c = _app(); r = c.post("/api/v1/quant/fixed-income/bond/analytics", json={"coupon_rate": 0.05, "face_value": 100, "maturity_date": "2034-01-01", "issue_date": "2024-01-01", "yield_rate": 0.05})
    assert r.status_code == 200, r.text
    b = r.json(); assert b["modified_duration"] > 0 and b["convexity"] > 0 and b["dv01"] > 0


def test_25_rolling_factor():
    c = _app(); m = _series(n=200, seed=1); a = (np.array(m) * 1.1).tolist()
    r = c.post("/api/v1/quant/factor-model/rolling", json={"asset_returns": a, "factors": {"MKT": m}, "window": 60, "min_periods": 30})
    assert r.status_code == 200 and r.json()["n_windows"] >= 1


def test_26_regression():
    c = _app(); x = list(range(100)); y = [2 * i + 1 for i in x]
    r = c.post("/api/v1/quant/regression", json={"x": x, "y": y})
    assert r.status_code == 200 and abs(r.json()["slope"] - 2) < 1e-6 and abs(r.json()["r_squared"] - 1) < 1e-6


def test_27_stationarity():
    c = _app(); r = c.post("/api/v1/quant/stationarity", json={"returns": _series(n=300)})
    assert r.status_code == 200 and "p_value" in r.json()


def test_28_backtest():
    c = _app(); r = c.post("/api/v1/quant/backtest", json={"prices": _prices()})
    assert r.status_code == 200 and "sharpe_ratio" in r.json() and "max_drawdown" in r.json()


def test_29_rebalance():
    c = _app(); r = c.post("/api/v1/quant/rebalance", json={"current_weights": {"A": 0.5, "B": 0.5}, "target_weights": {"A": 0.6, "B": 0.4}, "portfolio_value": 10000})
    assert r.status_code == 200 and r.json()["turnover"] > 0


def test_30_hurst():
    c = _app(); r = c.post("/api/v1/quant/hurst", json={"returns": _series(n=512)})
    assert r.status_code == 200 and "hurst_exponent" in r.json()


def test_422_on_insufficient():
    c = _app(); assert c.post("/api/v1/quant/ratios/sharpe", json={"returns": [0.01]}).status_code == 422
