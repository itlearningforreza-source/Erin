from fastapi import APIRouter, Depends, HTTPException, Query, status, Body
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from decimal import Decimal

from erin.api.core.database import get_sqlite_db, sqlite_transaction
from erin.api.models import (
    ValuationModelResponse, ValuationModelType, ValuationRunRequest, ValuationRunResponse
)
from erin.api.routers.auth import get_current_user

router = APIRouter(tags=["valuation"])

class ValuationModelCreate(BaseModel):
    model_type: ValuationModelType
    version: str
    methodology_spec: Dict[str, Any]
    parameters: Dict[str, Dict[str, Any]]

@router.get("/models", response_model=List[ValuationModelResponse])
async def get_valuation_models(db = Depends(get_sqlite_db)):
    # In a real implementation, this would query the database
    return []

@router.get("/models/{model_id}", response_model=ValuationModelResponse)
async def get_valuation_model(model_id: str, db = Depends(get_sqlite_db)):
    raise HTTPException(status_code=404, detail="Model not found")

@router.post("/models", response_model=ValuationModelResponse, status_code=status.HTTP_201_CREATED)
async def create_valuation_model(model: ValuationModelCreate, current_user = Depends(get_current_user), db = Depends(get_sqlite_db)):
    raise HTTPException(status_code=501, detail="Not implemented")

@router.post("/runs", response_model=Dict[str, str], status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def run_valuation(run: ValuationRunRequest, current_user = Depends(get_current_user), db = Depends(get_sqlite_db)):
    # Honest: no valuation model registry / async run pipeline is wired.
    # Do NOT fabricate a run_id + PENDING that can never complete.
    # Use POST /api/v1/valuation/dcf for a real, synchronous DCF.
    raise HTTPException(status_code=501, detail="valuation model registry/async runs not implemented; no run created. Use POST /api/v1/valuation/dcf.")

@router.get("/runs/{run_id}", response_model=ValuationRunResponse)
async def get_valuation_run(run_id: str, current_user = Depends(get_current_user), db = Depends(get_sqlite_db)):
    raise HTTPException(status_code=404, detail="Run not found")

@router.get("/runs", response_model=Dict[str, Any])
async def list_valuation_runs(
    company_id: Optional[str] = Query(None),
    limit: int = Query(20, le=100),
    current_user = Depends(get_current_user),
    db = Depends(get_sqlite_db)
):
    return {"items": [], "total": 0, "page": 1, "page_size": limit}

class DCFRunRequest(BaseModel):
    revenue_year_0: Decimal
    revenue_growth_years: List[Decimal]
    terminal_growth: Decimal
    ebitda_margin: Decimal
    depreciation_pct_revenue: Decimal
    capex_pct_revenue: Decimal
    nwc_pct_revenue: Decimal
    tax_rate: Decimal
    wacc: Decimal
    net_debt: Decimal
    cash: Decimal = Decimal("0")
    shares_outstanding: Decimal
    terminal_method: str = "gordon"
    exit_multiple: Optional[Decimal] = None


def _s(x: Decimal) -> str:
    return format(x, "f")


@router.post("/dcf", response_model=Dict[str, Any])
async def run_dcf(run: DCFRunRequest, current_user = Depends(get_current_user)):
    """Real, synchronous DCF (FCFF). Deterministic; no AI numeric source.

    Rejects mathematically invalid inputs. All monetary outputs are strings
    (exact decimal), not floats.
    """
    from erin.market_intel.valuation.engine import DCFEngine, DCFInputs

    if not run.revenue_growth_years:
        raise HTTPException(status_code=422, detail="revenue_growth_years must be non-empty")
    if run.wacc <= run.terminal_growth:
        raise HTTPException(status_code=422, detail="WACC must be greater than terminal growth")
    if run.shares_outstanding <= 0:
        raise HTTPException(status_code=422, detail="shares_outstanding must be > 0")
    if run.terminal_method not in ("gordon", "exit_multiple"):
        raise HTTPException(status_code=422, detail="terminal_method must be 'gordon' or 'exit_multiple'")
    if run.terminal_method == "exit_multiple" and (run.exit_multiple is None or run.exit_multiple <= 0):
        raise HTTPException(status_code=422, detail="exit_multiple must be > 0 for terminal_method='exit_multiple'")

    inputs = DCFInputs(
        revenue_year_0=run.revenue_year_0,
        revenue_growth_years=list(run.revenue_growth_years),
        terminal_growth=run.terminal_growth,
        ebitda_margin=run.ebitda_margin,
        depreciation_pct_revenue=run.depreciation_pct_revenue,
        capex_pct_revenue=run.capex_pct_revenue,
        nwc_pct_revenue=run.nwc_pct_revenue,
        tax_rate=run.tax_rate,
        wacc=run.wacc,
        net_debt=run.net_debt,
        cash=run.cash,
        shares_outstanding=run.shares_outstanding,
        terminal_method=run.terminal_method,
        exit_multiple=run.exit_multiple,
    )
    out = DCFEngine().run_dcf(inputs)
    return {
        "model": "DCF_FCFF",
        "enterprise_value": _s(out.enterprise_value),
        "equity_value": _s(out.equity_value),
        "value_per_share": _s(out.value_per_share),
        "pv_explicit_fcf": _s(out.pv_explicit_fcf),
        "pv_terminal_value": _s(out.pv_terminal_value),
        "terminal_value": _s(out.terminal_value),
        "terminal_year_fcf": _s(out.terminal_year_fcf),
        "wacc": _s(out.wacc),
        "terminal_growth": _s(out.terminal_growth),
        "equity_value_convention": "EV - net_debt (net_debt = total_debt - cash); cash not added back",
        "numeric_type": "decimal-string",
        "provenance": "computed by erin.market_intel.valuation.engine.DCFEngine; inputs supplied by caller; no market data injected",
    }

