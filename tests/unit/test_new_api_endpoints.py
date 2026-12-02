"""End-to-end checks for new optimization + risk endpoints (auth/db overridden)."""

import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

from erin.api.routers import optimization, risk
from erin.api.routers.auth import get_current_user
from erin.api.core.database import get_sqlite_db


def _app(router, prefix):
    app = FastAPI()
    app.include_router(router, prefix=prefix)
    app.dependency_overrides[get_current_user] = lambda: {"id": "tester", "username": "t", "is_active": True}
    app.dependency_overrides[get_sqlite_db] = lambda: None
    return TestClient(app)


def _synthetic(n=120, seed=3):
    rng = np.random.default_rng(seed)
    a = rng.normal(0.0005, 0.01, n)
    b = rng.normal(0.0008, 0.02, n)
    return np.column_stack([a, b])


def test_optimize_min_variance_endpoint():
    c = _app(optimization.router, "/api/v1/optimize")
    R = _synthetic()
    r = c.post(
        "/api/v1/optimize/portfolio",
        json={
            "assets": ["A", "B"],
            "returns": R.tolist(),
            "method": "MIN_VARIANCE",
            "periods_per_year": 252,
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert abs(sum(body["weights"].values()) - 1.0) < 1e-3
    assert body["weights"]["A"] >= body["weights"]["B"] - 1e-6
    assert body["n_observations"] == R.shape[0]
    assert body["n_assets"] == 2
    assert body["success"] is True


def test_optimize_rejects_ragged_matrix():
    c = _app(optimization.router, "/api/v1/optimize")
    r = c.post(
        "/api/v1/optimize/portfolio",
        json={"assets": ["A", "B"], "returns": [[0.01, 0.02], [0.03]], "method": "MAX_SHARPE"},
    )
    assert r.status_code == 422


def test_optimize_methods_list():
    c = _app(optimization.router, "/api/v1/optimize")
    r = c.get("/api/v1/optimize/methods")
    assert r.status_code == 200 and "MAX_SHARPE" in r.json() and "RISK_PARITY" in r.json()


def test_var_calculate_historical_endpoint():
    c = _app(risk.router, "/api/v1/risk")
    rng = np.random.default_rng(7)
    returns = rng.normal(0.0005, 0.01, 500).tolist()
    r = c.post(
        "/api/v1/risk/var/calculate",
        json={"portfolio_returns": returns, "portfolio_value": 100000, "method": "HISTORICAL", "confidence_level": 0.95},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["method"] == "HISTORICAL"
    assert body["n_observations"] == 500
    assert body["var_value"] > 0
    assert body["es_value"] is not None
    assert body["var_currency"] == "USD"


def test_var_rejects_insufficient_data():
    c = _app(risk.router, "/api/v1/risk")
    r = c.post(
        "/api/v1/risk/var/calculate",
        json={"portfolio_returns": [0.01, -0.01, 0.02], "portfolio_value": 1000},
    )
    assert r.status_code == 422


def test_var_unknown_method_422():
    c = _app(risk.router, "/api/v1/risk")
    rng = np.random.default_rng(1)
    r = c.post(
        "/api/v1/risk/var/calculate",
        json={"portfolio_returns": rng.normal(0, 0.01, 100).tolist(), "portfolio_value": 1000, "method": "NOPE"},
    )
    assert r.status_code == 422
