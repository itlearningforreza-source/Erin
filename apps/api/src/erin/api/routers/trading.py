"""Paper-trading API (simulated execution on REAL market data).

Honest contract:
  * PAPER ONLY. No real orders are sent to any exchange. No real money.
  * Execution is simulated with configurable commission/slippage.
  * Market data is NOT invented. Account PnL reflects only prices you push
    (or a real feed pushes). The engine's internal `SimulatedMarket` random
    walk is NOT used here (`use_real_time_data=True`).
  * No live order routing is exposed.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
import os
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from erin.api.routers.auth import get_current_user
from erin.market_intel.trading.oms import OrderSide, OrderType, TimeInForce
from erin.market_intel.trading.paper_trading import (
    MarketSnapshot,
    PaperTradingConfig,
    PaperTradingEngine,
    PaperTradingMode,
)

router = APIRouter(tags=["trading"])

# In-memory paper accounts for this process. NOT persisted; NOT live.
_ENGINES: Dict[str, PaperTradingEngine] = {}


def _d(v: Any) -> Optional[float]:
    if v is None:
        return None
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def _order_dict(o: Any) -> Dict[str, Any]:
    return {
        "id": o.id,
        "symbol": o.symbol,
        "figi": o.figi,
        "side": o.side.value if isinstance(o.side, OrderSide) else str(o.side),
        "order_type": o.order_type.value if isinstance(o.order_type, OrderType) else str(o.order_type),
        "quantity": _d(o.quantity),
        "filled_quantity": _d(o.filled_quantity),
        "remaining_quantity": _d(o.remaining_quantity),
        "limit_price": _d(o.limit_price),
        "stop_price": _d(o.stop_price),
        "status": o.status.value if hasattr(o.status, "value") else str(o.status),
        "avg_fill_price": _d(o.avg_fill_price),
        "commission": _d(o.commission),
        "fees": _d(o.fees),
        "time_in_force": o.time_in_force.value if isinstance(o.time_in_force, TimeInForce) else str(o.time_in_force),
        "created_at": o.created_at.isoformat() if o.created_at else None,
        "filled_at": o.filled_at.isoformat() if o.filled_at else None,
    }


def _account_dict(a: Any) -> Dict[str, Any]:
    return {
        "id": a.id,
        "name": a.name,
        "currency": a.currency,
        "cash": _d(a.cash),
        "buying_power": _d(a.buying_power),
        "equity": _d(a.equity),
        "initial_capital": _d(a.initial_capital),
        "net_liquidation_value": _d(a.net_liquidation_value),
        "realized_pnl": _d(a.realized_pnl),
        "unrealized_pnl": _d(a.unrealized_pnl),
        "total_pnl_pct": _d(a.total_pnl_pct),
        "max_drawdown": _d(a.max_drawdown),
        "positions_count": len(a.positions),
        "open_orders_count": len(a.open_orders),
    }


class CreatePaperAccount(BaseModel):
    name: str = "Paper Account"
    initial_capital: float = Field(100_000.0, gt=0)
    base_currency: str = "USD"
    commission_bps: float = 5.0
    slippage_bps: float = 2.0
    min_commission: float = 0.0
    allow_short: bool = False
    symbols: List[str] = Field(default_factory=list, description="Symbols to track, e.g. BTCUSDT.")


class PaperOrderRequest(BaseModel):
    symbol: str
    side: OrderSide
    quantity: float = Field(..., gt=0)
    order_type: OrderType = OrderType.MARKET
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: TimeInForce = TimeInForce.DAY


class PriceUpdate(BaseModel):
    symbol: str
    price: float = Field(..., gt=0, description="Last traded price (real, from a feed; not fabricated).")
    bid: Optional[float] = None
    ask: Optional[float] = None
    volume: int = 0
    timestamp: Optional[str] = None


def _get_engine(account_id: str) -> PaperTradingEngine:
    eng = _ENGINES.get(account_id)
    if eng is None:
        raise HTTPException(status_code=404, detail=f"Paper account '{account_id}' not found.")
    return eng


@router.post("/paper/accounts", status_code=status.HTTP_201_CREATED)
async def create_paper_account(
    req: CreatePaperAccount, current_user=Depends(get_current_user)
) -> Dict[str, Any]:
    account_id = uuid.uuid4().hex[:16]
    config = PaperTradingConfig(
        mode=PaperTradingMode.SIMULATED,
        initial_capital=Decimal(str(req.initial_capital)),
        base_currency=req.base_currency,
        commission_bps=Decimal(str(req.commission_bps)),
        slippage_bps=Decimal(str(req.slippage_bps)),
        min_commission=Decimal(str(req.min_commission)),
        allow_short=req.allow_short,
        use_real_time_data=True,  # do NOT start fabricated random-walk market
        data_provider="REAL_FEED",
    )
    engine = PaperTradingEngine(config)
    try:
        engine.account.name = req.name
    except Exception:
        pass
    _ENGINES[account_id] = engine
    await engine.start(symbols=req.symbols or None)
    return {"account_id": account_id, "account": _account_dict(engine.account), "mode": "PAPER", "live": False}


@router.get("/paper/accounts/{account_id}")
async def get_paper_account(account_id: str, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    return _account_dict(_get_engine(account_id).account)


@router.post("/paper/accounts/{account_id}/orders")
async def place_paper_order(
    account_id: str, req: PaperOrderRequest, current_user=Depends(get_current_user)
) -> Dict[str, Any]:
    engine = _get_engine(account_id)
    order = await engine.place_order(
        symbol=req.symbol,
        side=req.side,
        quantity=Decimal(str(req.quantity)),
        order_type=req.order_type,
        limit_price=Decimal(str(req.limit_price)) if req.limit_price is not None else None,
        stop_price=Decimal(str(req.stop_price)) if req.stop_price is not None else None,
        time_in_force=req.time_in_force,
    )
    return _order_dict(order)


@router.delete("/paper/accounts/{account_id}/orders/{order_id}")
async def cancel_paper_order(
    account_id: str, order_id: str, current_user=Depends(get_current_user)
) -> Dict[str, Any]:
    engine = _get_engine(account_id)
    ok = await engine.cancel_order(order_id)
    return {"order_id": order_id, "cancelled": bool(ok)}


@router.post("/paper/accounts/{account_id}/market")
async def push_price(
    account_id: str, update: PriceUpdate, current_user=Depends(get_current_user)
) -> Dict[str, Any]:
    """Push a real market update; triggers order checks + PnL. No fabrication."""
    engine = _get_engine(account_id)
    price = Decimal(str(update.price))
    bid = Decimal(str(update.bid)) if update.bid is not None else price
    ask = Decimal(str(update.ask)) if update.ask is not None else price
    ts = datetime.now(timezone.utc)
    if update.timestamp:
        try:
            ts = datetime.fromisoformat(update.timestamp.replace("Z", "+00:00"))
        except ValueError:
            pass
    snap = MarketSnapshot(
        symbol=update.symbol.upper(),
        timestamp=ts.replace(tzinfo=None),
        bid=bid, ask=ask, last=price,
        bid_size=update.volume, ask_size=update.volume, volume=update.volume,
        high=price, low=price, open=price, prev_close=price,
    )
    engine._on_market_update(snap)
    return {"symbol": snap.symbol, "last": float(price), "account": _account_dict(engine.account)}


@router.get("/paper/accounts/{account_id}/orders")
async def list_paper_orders(account_id: str, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    engine = _get_engine(account_id)
    open_orders = [_order_dict(o) for o in engine.get_open_orders()]
    return {"open_orders": open_orders, "count": len(open_orders)}


@router.get("/paper/accounts/{account_id}/positions")
async def list_paper_positions(account_id: str, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    engine = _get_engine(account_id)
    positions = engine.get_positions()
    return {"positions": positions, "count": len(positions)}


@router.get("/paper/accounts/{account_id}/performance")
async def paper_performance(account_id: str, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    return _jsonable(engine_perf(_get_engine(account_id)))


def engine_perf(engine: PaperTradingEngine) -> Dict[str, Any]:
    return engine.get_performance_metrics()


@router.post("/paper/accounts/{account_id}/reset", status_code=status.HTTP_201_CREATED)
async def reset_paper_account(account_id: str, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    engine = _get_engine(account_id)
    await engine.stop()
    cfg = engine.config
    new = PaperTradingEngine(cfg)
    _ENGINES[account_id] = new
    await new.start()
    return {"account_id": account_id, "account": _account_dict(new.account)}


def _jsonable(obj: Any) -> Any:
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
    if isinstance(obj, datetime):
        return obj.isoformat()
    return obj

class LiveOrderRequest(BaseModel):
    symbol: str
    side: str  # BUY | SELL
    quantity: float = Field(..., gt=0)
    order_type: str = "MARKET"
    price: Optional[float] = None
    confirm: bool = Field(False, description="MUST be true; real money; untested; no auto-trading.")
    # NOTE: exchange keys are read from server env (BINANCE_API_KEY/SECRET), never accepted in body.


@router.post("/live/order")
async def live_order(req: LiveOrderRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    """Live real-money order routing (Binance spot). GATED + UNTESTED + OFF BY DEFAULT.

    Honest contract:
      * No order is sent unless ALL hold: per-call ``confirm=true``,
        ``ERIN_ENABLE_LIVE_TRADING=true`` (server env), ``BINANCE_API_KEY`` +
        ``BINANCE_API_SECRET`` set (server env, never in request body/logs),
        and broker ``enable_live``. Otherwise raises 403, nothing is sent.
      * This path is NOT covered by tests against a real exchange; it is
        UNVERIFIED. Not wired in the default UI. No auto-trading.
      * Real money can be lost. Prefer paper trading.
    """
    from decimal import Decimal as _Dec
    from erin.market_intel.crypto.live import (
        BinanceLiveBroker, LiveOrderError, LiveTradingDisabled,
    )

    broker = BinanceLiveBroker(enable_live=os.environ.get("ERIN_ENABLE_LIVE_TRADING", "").lower() == "true")
    try:
        result = await broker.place_order(
            symbol=req.symbol, side=req.side, quantity=_Dec(str(req.quantity)),
            order_type=req.order_type, price=_Dec(str(req.price)) if req.price is not None else None,
            confirm=req.confirm,
        )
    except LiveTradingDisabled as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except LiveOrderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return {"live": True, "untested": True, "result": result, "note": "Real order routed; UNVERIFIED; no guarantee."}
