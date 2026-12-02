"""Quant API: Monte Carlo, option pricing, factor models, distributions. No network."""

import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

from erin.api.routers import quant
from erin.api.routers.auth import get_current_user


def _app():
    app = FastAPI()
    app.include_router(quant.router, prefix="/api/v1/quant")
    app.dependency_overrides[get_current_user] = lambda: {"id": "t", "username": "t", "is_active": True}
    return TestClient(app)


def test_monte_carlo_gbm_reproducible_and_summary():
    c = _app()
    body = {"model": "GBM", "S0": 100, "mu": 0.05, "sigma": 0.2, "time_horizon": 1.0, "n_steps": 50, "n_paths": 5000, "seed": 42}
    r1 = c.post("/api/v1/quant/monte-carlo", json=body).json()
    r2 = c.post("/api/v1/quant/monte-carlo", json=body).json()
    assert r1["is_simulation"] is True and r1["model"] == "GBM"
    assert r1["terminal_price"]["mean"] == r2["terminal_price"]["mean"]  # seed reproducible
    # GBM risk-neutral-ish drift: terminal mean ~ S0*exp(mu*T)
    assert abs(r1["terminal_price"]["mean"] - 100 * np.exp(0.05)) < 5
    assert "50" in r1["terminal_price"]["percentiles"]


def test_option_bsm_known_value_and_greeks():
    c = _app()
    r = c.post("/api/v1/quant/options/price", json={"option_type": "call", "S": 100, "K": 100, "T": 1, "r": 0.05, "q": 0, "sigma": 0.2, "model": "BSM"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert abs(b["price"] - 10.4506) < 0.01  # classic BSM value
    assert abs(b["greeks"]["delta"] - 0.6368) < 0.01
    assert b["model"] == "BSM"


def test_option_put_and_binomial():
    c = _app()
    put = c.post("/api/v1/quant/options/price", json={"option_type": "put", "S": 100, "K": 100, "T": 1, "r": 0.05, "q": 0, "sigma": 0.2, "model": "BSM"}).json()
    assert abs(put["price"] - 5.5735) < 0.01
    binom = c.post("/api/v1/quant/options/price", json={"option_type": "call", "S": 100, "K": 100, "T": 1, "r": 0.05, "q": 0, "sigma": 0.2, "model": "BINOMIAL", "binomial_steps": 500}).json()
    assert abs(binom["price"] - 10.4506) < 0.1  # converges to BSM


def test_option_unknown_model_422():
    c = _app()
    r = c.post("/api/v1/quant/options/price", json={"option_type": "call", "S": 100, "K": 100, "T": 1, "r": 0.05, "sigma": 0.2, "model": "XYZ"})
    assert r.status_code == 422


def test_factor_model_capm():
    c = _app()
    rng = np.random.default_rng(0)
    n = 300
    mkt = rng.normal(0.0005, 0.01, n)
    asset = 0.0002 + 1.3 * mkt + rng.normal(0, 0.003, n)
    r = c.post("/api/v1/quant/factor-model", json={"asset_returns": asset.tolist(), "factors": {"MKT": mkt.tolist()}, "method": "OLS"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert abs(b["betas"]["MKT"] - 1.3) < 0.15
    assert b["n_observations"] == n and b["r_squared"] > 0.5


def test_distribution_fit_normal():
    c = _app()
    rng = np.random.default_rng(1)
    data = rng.normal(0, 1, 1000).tolist()
    r = c.post("/api/v1/quant/distribution/fit", json={"data": data, "dist_type": "NORMAL"})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["converged"] is True and abs(b["params"].get("loc", b["params"].get("mu", 0))) < 0.2


def test_distributions_list():
    c = _app()
    r = c.get("/api/v1/quant/distributions")
    assert r.status_code == 200 and "NORMAL" in r.json()
