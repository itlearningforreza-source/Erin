from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import date, datetime

from erin.api.core.database import get_sqlite_db, sqlite_transaction
from erin.api.models import (
    VaRModelResponse, VaRResult, VaRModelBase
)
import secrets
from erin.api.routers.auth import get_current_user
from fastapi import Body
from pydantic import Field
import numpy as np
from decimal import Decimal

router = APIRouter(tags=["risk"])

@router.get("/var/models", response_model=List[VaRModelResponse])
async def get_var_models(db = Depends(get_sqlite_db)):
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT * FROM var_models WHERE is_active = 1")
        return [VaRModelResponse(**dict(row)) for row in cursor.fetchall()]

@router.post("/var/models", response_model=VaRModelResponse, status_code=status.HTTP_201_CREATED)
async def create_var_model(model: VaRModelBase, current_user = Depends(get_current_user), db = Depends(get_sqlite_db)):
    with sqlite_transaction() as conn:
        model_id = secrets.token_urlsafe(16)
        now = datetime.utcnow()
        conn.execute(
            """INSERT INTO var_models (id, name, method, confidence_level, horizon_days, lookback_days, 
               distribution_assumption, n_simulations, created_by, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (model_id, model.name, model.method.value, model.confidence_level, model.horizon_days,
             model.lookback_days, model.distribution_assumption, model.n_simulations,
             current_user["id"], datetime.utcnow())
        )
        
        cursor = conn.execute("SELECT * FROM var_models WHERE id = ?", (model_id,))
        return VaRModelResponse(**dict(cursor.fetchone()))

@router.get("/var/models/{model_id}", response_model=VaRModelResponse)
async def get_var_model(model_id: str, db = Depends(get_sqlite_db)):
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT * FROM var_models WHERE id = ?", (model_id,))
        model = cursor.fetchone()
        if not model:
            raise HTTPException(status_code=404, detail="VaR model not found")
        return VaRModelResponse(**dict(model))

class VaRCalculateRequest(BaseModel):
    """VaR calculation request. No fabricated returns; caller supplies data."""
    portfolio_returns: List[float] = Field(..., description="Periodic portfolio returns (e.g. daily). >=30 obs required.")
    portfolio_value: float = Field(..., gt=0, description="Current portfolio value (currency units).")
    method: str = Field("HISTORICAL", description="HISTORICAL|PARAMETRIC|PARAMETRIC_EWMA|MONTE_CARLO|CORNISH_FISHER|EXTREME_VALUE")
    confidence_level: float = Field(0.95, gt=0, lt=1)
    horizon_days: int = Field(1, ge=1)
    lookback_days: int = Field(252, ge=30)
    n_simulations: int = Field(10000, ge=1000, le=1_000_000)
    lambda_ewma: float = Field(0.94, gt=0, lt=1)
    currency: str = "USD"
    portfolio_id: Optional[str] = None

@router.post("/var/calculate", response_model=Dict[str, Any])
async def calculate_var(
    req: VaRCalculateRequest,
    current_user = Depends(get_current_user),
    db = Depends(get_sqlite_db)
):
    """Calculate VaR + Expected Shortfall with a real `VaREngine`.

    Returns honest error on insufficient data; nothing is fabricated.
    NOTE: This computes risk; it does NOT create/store a var_results row and
    returns the result synchronously (no async job pipeline).
    """
    from erin.market_intel.risk.var_engine import VaRConfig, VaREngine, VaRMethod

    returns = np.asarray(req.portfolio_returns, dtype=float)
    if returns.size < 30:
        raise HTTPException(status_code=422, detail="Insufficient data for VaR (minimum 30 observations).")
    if not np.isfinite(returns).all():
        raise HTTPException(status_code=422, detail="portfolio_returns contain NaN/inf.")
    try:
        method = VaRMethod(req.method.upper())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Unknown VaR method '{req.method}'.") from exc

    config = VaRConfig(
        method=method,
        confidence_level=Decimal(str(req.confidence_level)),
        horizon_days=req.horizon_days,
        lambda_ewma=Decimal(str(req.lambda_ewma)),
        n_simulations=req.n_simulations,
        lookback_days=req.lookback_days,
    )
    engine = VaREngine()
    try:
        var_value, es_value, details = engine.calculate_var(
            returns, Decimal(str(req.portfolio_value)), config
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "portfolio_id": req.portfolio_id,
        "method": method.value,
        "confidence_level": req.confidence_level,
        "horizon_days": req.horizon_days,
        "lookback_days": req.lookback_days,
        "n_observations": int(returns.size),
        "portfolio_value": req.portfolio_value,
        "var_value": float(var_value),
        "es_value": float(es_value) if es_value is not None else None,
        "var_currency": req.currency,
        "es_currency": req.currency,
        "var_pct": float(var_value) / req.portfolio_value,
        "details": _jsonable(details),
        "note": "Risk estimate from supplied returns only; not investment advice; past != future.",
    }

@router.get("/var/results/{result_id}", response_model=VaRResult)
async def get_var_result(result_id: str, current_user = Depends(get_current_user), db = Depends(get_sqlite_db)):
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT * FROM var_results WHERE id = ?", (result_id,))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="VaR result not found")
        return VaRResult(**dict(result))

@router.get("/var/results", response_model=Dict[str, Any])
async def get_var_results(
    portfolio_id: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    current_user = Depends(get_current_user),
    db = Depends(get_sqlite_db)
):
    with sqlite_transaction() as conn:
        query = "SELECT * FROM var_results WHERE 1=1"
        params = []
        
        if portfolio_id:
            query += " AND portfolio_id = ?"
            params.append(portfolio_id)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        return {"items": results, "total": len(results), "page": 1, "page_size": limit}

# Stress Tests
class StressTestCreate(BaseModel):
    name: str
    scenario_type: str  # HISTORICAL, HYPOTHETICAL, REGULATORY
    shocks: Dict[str, Dict[str, Any]]
    portfolio_id: str

class StressTestResponse(BaseModel):
    id: str
    name: str
    scenario_type: str
    shocks: Dict[str, Dict[str, Any]]
    portfolio_id: str
    results: Optional[Dict[str, Any]] = None
    created_at: datetime
    created_by: str

    model_config = ConfigDict(from_attributes=True)

@router.post("/stress-tests", response_model=StressTestResponse, status_code=status.HTTP_201_CREATED)
async def create_stress_test(test: StressTestCreate, current_user = Depends(get_current_user), db = Depends(get_sqlite_db)):
    raise HTTPException(status_code=501, detail="Not implemented")

@router.get("/stress-tests/{test_id}", response_model=StressTestResponse)
async def get_stress_test(test_id: str, current_user = Depends(get_current_user), db = Depends(get_sqlite_db)):
    raise HTTPException(status_code=404, detail="Not implemented")



def _jsonable(obj):
    """Best-effort convert numpy/Decimal to JSON-safe primitives."""
    import numpy as _np
    from decimal import Decimal as _Dec
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, _np.ndarray):
        return [_jsonable(v) for v in obj.tolist()]
    if isinstance(obj, (_np.floating, _np.integer)):
        return obj.item()
    if isinstance(obj, _Dec):
        return float(obj)
    return obj
