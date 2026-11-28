"""Rate limiting + readiness health (production hardening)."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from erin.api.middleware.rate_limit import RateLimitMiddleware, _limit_for

def test_limit_for_heavy_vs_default():
    assert _limit_for("/api/v1/quotes/X/history", 100, 10) == 10
    assert _limit_for("/api/v1/valuation/dcf", 100, 10) == 10
    assert _limit_for("/api/v1/instruments", 100, 10) == 100

def test_rate_limit_returns_429_and_exempt_health():
    app = FastAPI()
    app.add_middleware(RateLimitMiddleware, default_limit=2, burst_limit=2, heavy_limit=1)
    @app.get("/x")
    def x(): return {"ok": True}

    @app.get("/health")
    def h(): return {"status":"healthy"}
    c = TestClient(app)
    assert c.get("/x").status_code == 200
    assert c.get("/x").status_code == 200
    r = c.get("/x")
    assert r.status_code == 429 and r.headers.get("Retry-After")
    # health exempt
    for _ in range(5): assert c.get("/health").status_code == 200

def test_health_readiness_and_live():
    from erin.api.main import app
    with TestClient(app) as c:
        live = c.get("/health/live"); assert live.status_code == 200 and live.json()["status"] == "alive"
        h = c.get("/health"); assert h.status_code == 200
        body = h.json()
        assert "checks" in body and "database" in body["checks"] and "schema_version" in body["checks"]
        assert body["checks"]["app"] is True
        assert "no real-time" in body["note"]
