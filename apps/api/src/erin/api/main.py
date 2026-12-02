from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from erin.api.core.config import settings
from erin.api.core.database import init_db, get_sqlite_connection
from erin.api.middleware.rate_limit import RateLimitMiddleware
from erin.api.routers import auth, market_data, instruments, watchlists, companies, valuation, portfolios, risk, fixed_income, derivatives, workspace, ai, admin, data_health, optimization, trading, crypto, ai_agents, quant, quant_features

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    pass

app = FastAPI(
    title="ERIN API",
    description="Enterprise Research, Investment & Intelligence Network API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-process rate limiting (LEAN; gateway in production for multi-replica).
app.add_middleware(
    RateLimitMiddleware,
    default_limit=settings.RATE_LIMIT_DEFAULT,
    burst_limit=settings.RATE_LIMIT_BURST,
    heavy_limit=settings.RATE_LIMIT_HEAVY,
)

# Routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(market_data.router, prefix="/api/v1/quotes", tags=["market-data"])
app.include_router(instruments.router, prefix="/api/v1/instruments", tags=["instruments"])
app.include_router(watchlists.router, prefix="/api/v1/watchlists", tags=["watchlists"])
app.include_router(companies.router, prefix="/api/v1/companies", tags=["companies"])
app.include_router(valuation.router, prefix="/api/v1/valuation", tags=["valuation"])
app.include_router(portfolios.router, prefix="/api/v1/portfolios", tags=["portfolios"])
app.include_router(risk.router, prefix="/api/v1/risk", tags=["risk"])
app.include_router(fixed_income.router, prefix="/api/v1/fixed-income", tags=["fixed-income"])
app.include_router(derivatives.router, prefix="/api/v1/derivatives", tags=["derivatives"])
app.include_router(workspace.router, prefix="/api/v1/workspace", tags=["workspace"])
app.include_router(ai.router, prefix="/api/v1/ai", tags=["ai"])
app.include_router(ai_agents.router, prefix="/api/v1/ai", tags=["ai"])
app.include_router(optimization.router, prefix="/api/v1/optimize", tags=["optimization"])
app.include_router(quant.router, prefix="/api/v1/quant", tags=["quant"])
app.include_router(quant_features.router, prefix="/api/v1/quant", tags=["quant"])
app.include_router(trading.router, prefix="/api/v1/trading", tags=["trading"])
app.include_router(crypto.router, prefix="/api/v1/crypto", tags=["crypto"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["admin"])
app.include_router(data_health.router, prefix="/api/v1/admin/health/data", tags=["data-health"])

@app.get("/health")
async def health_check():
    """Readiness: app up AND database reachable. Honest, not just 'healthy'."""
    checks: dict = {"app": True}
    db_ok = False
    schema_version = None
    try:
        conn = get_sqlite_connection()
        try:
            conn.execute("SELECT 1").fetchone()
            row = conn.execute("SELECT COALESCE(MAX(version),0) FROM schema_version").fetchone()
            schema_version = int(row[0]) if row and row[0] is not None else 0
            db_ok = True
        finally:
            conn.close()
    except Exception as e:
        checks["db_error"] = type(e).__name__  # no secrets; no stack
    checks["database"] = db_ok
    checks["schema_version"] = schema_version
    status = "healthy" if db_ok else "degraded"
    return {"status": status, "version": "0.1.0", "checks": checks,
            "note": "no real-time provider health; data freshness separate"}


@app.get("/health/live")
async def liveness():
    return {"status": "alive", "version": "0.1.0"}

if __name__ == "__main__":
    uvicorn.run(
        "erin.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
