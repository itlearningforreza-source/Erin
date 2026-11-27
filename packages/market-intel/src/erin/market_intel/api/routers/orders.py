"""Orders Router.

IMPORTANT — HONESTY / SAFETY CONTRACT
=====================================
This router is part of `erin.market_intel.api`, which is a NON-PRODUCTION
scaffold and is NOT the served ERIN API (`erin.api.main:app`).

Order management is NOT implemented and is NOT connected to any broker, OMS,
paper-trading engine, or real-time feed. Per ERIN policy:

- Live order placement is DISABLED unless explicitly configured and approved.
- An AI agent must NEVER autonomously place real trades.
- No fabricated orders, fills, cancellations, or prices are returned.

Previously this router returned hardcoded fabricated data (e.g. a pretend
AAPL order `ord_1`, `status="FILLED"`, `limit_price=150.0`, hardcoded
timestamps `2024-01-15T10:00:00Z`, and `"Order cancelled"`), which implied
orders were accepted/filled when nothing happened. That has been removed.

Endpoints honestly return HTTP 501 Not Implemented (no order created, no
fill recorded, nothing cancelled) or an empty list. No input is executed.
"""

from typing import List, Optional
from enum import Enum

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(tags=["Orders"])

_NOT_IMPLEMENTED = (
    "Order management is not implemented in this scaffold and is not connected "
    "to any broker. Live order placement is disabled. No order was created, "
    "no fill recorded, nothing was cancelled."
)


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"


class TimeInForce(str, Enum):
    DAY = "DAY"
    GTC = "GTC"
    IOC = "IOC"
    FOK = "FOK"


class OrderCreate(BaseModel):
    symbol: str = Field(..., min_length=1)
    side: OrderSide
    order_type: OrderType = OrderType.MARKET
    quantity: float = Field(..., gt=0)
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: TimeInForce = TimeInForce.DAY


@router.post("/", response_model=dict)
async def create_order(order: OrderCreate):
    """Disabled. Does NOT create or execute any order. Returns 501."""
    raise HTTPException(status_code=501, detail=_NOT_IMPLEMENTED)


@router.get("/", response_model=List[dict])
async def get_orders(
    status: Optional[str] = None,
    symbol: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
):
    """No order store exists. Honestly returns an empty list (no fabricated orders)."""
    return []


@router.get("/{order_id}")
async def get_order(order_id: str):
    """No order store exists. Returns 501; never returns fabricated order data."""
    raise HTTPException(status_code=501, detail=_NOT_IMPLEMENTED)


@router.delete("/{order_id}")
async def cancel_order(order_id: str):
    """Disabled. Nothing is cancelled. Returns 501."""
    raise HTTPException(status_code=501, detail=_NOT_IMPLEMENTED)


@router.get("/{order_id}/fills")
async def get_order_fills(order_id: str):
    """No fills exist. Honestly returns an empty list."""
    return []
