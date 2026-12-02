"""Extended quant: exotic options, PCA, component VaR, VaR backtest, stress."""

import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

from erin.api.routers import quant
from erin.api.routers.auth import get_current_user


def _app():
    app = FastAPI(); app.include_router(quant.router, prefix="/api/v1/quant")
    app.dependency_overrides[get_current_user] = lambda: {"id": "t", "username": "t", "is_active": True}
    return TestClient(app)


def test_asian_option():
    c = _app()
    r = c.post("/api/v1/quant/options/exotic", json={"kind": "asian", "S0": 100, "K": 100, "T": 1, "r": 0.05, "sigma": 0.2, "n_paths": 8000, "n_steps": 50})
    assert r.status_code == 200, r.text
    b = r.json(); assert b["kind"] == "asian" and b["is_simulation"] and b["price"] >= 0 and "std_error" in b


def test_barrier_requires_barrier():
    c = _app()
    r = c.post("/api/v1/quant/options/exotic", json={"kind": "barrier", "S0": 100, "K": 100, "T": 1, "sigma": 0.2, "n_paths": 5000})
    assert r.status_code == 422


def test_american_option():
    c = _app()
    r = c.post("/api/v1/quant/options/exotic", json={"kind": "american", "S0": 100, "K": 100, "T": 1, "r": 0.05, "sigma": 0.2, "option_type": "put", "n_paths": 8000, "n_steps": 50})
    assert r.status_code == 200 and r.json()["price"] >= 0


def test_pca():
    c = _app()
    rng = np.random.default_rng(0)
    R = rng.normal(0, 0.01, (200, 3))
    r = c.post("/api/v1/quant/factor-model/pca", json={"returns": R.tolist(), "n_components": 3})
    assert r.status_code == 200, r.text
    b = r.json(); assert b["n_components"] == 3 and len(b["components"]) == 3
    assert abs(sum(b["explained_variance_ratio"]) - 1.0) < 1e-6


def test_component_var():
    c = _app()
    rng = np.random.default_rng(2)
    R = rng.normal(0.0005, 0.01, (200, 2))
    r = c.post("/api/v1/quant/var/component", json={"returns_matrix": R.tolist(), "weights": [0.5, 0.5], "portfolio_value": 100000, "method": "HISTORICAL"})
    assert r.status_code == 200, r.text
    b = r.json(); assert b["portfolio_var"] > 0 and "asset_0" in b["component_var"]


def test_var_backtest():
    c = _app()
    rng = np.random.default_rng(3)
    returns = rng.normal(0.0005, 0.01, 600).tolist()
    r = c.post("/api/v1/quant/var/backtest", json={"returns": returns, "portfolio_value": 100000, "method": "HISTORICAL", "test_start": 252})
    assert r.status_code == 200, r.text
    b = r.json(); assert "kupiec_p_value" in b and b["basel_zone"] in ("GREEN", "YELLOW", "RED")


def test_stress_test_all_scenarios():
    c = _app()
    r = c.post("/api/v1/quant/stress-test", json={"portfolio_weights": {"A": 0.5, "B": 0.5}, "portfolio_value": 100000, "all_scenarios": True})
    assert r.status_code == 200, r.text
    b = r.json(); assert b["mode"] == "all_scenarios" and "scenarios" in b and "summary" in b
    assert "2008_FINANCIAL_CRISIS" in b["scenarios"]
