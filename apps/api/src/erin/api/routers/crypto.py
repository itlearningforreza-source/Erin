"""Crypto market data API: real-time (exchange) quotes + real-time streaming.

Honest contract:
  * Real-time means a live exchange feed (Binance public streams). No synthetic
    random-walk data. No API key required for market data.
  * No order placement. No live trading. Paper trading is under /trading.
  * Network failure -> 503 with honest message; no fabricated prices.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status

from erin.api.routers.auth import get_current_user
from erin.market_intel.crypto import (
    BinanceCryptoFeed,
    CryptoFeedError,
    normalize_symbol,
)
from erin.market_intel.domain.interfaces import DataFrequency

router = APIRouter(tags=["crypto"])

_feed = BinanceCryptoFeed()


def _ticker_dict(t: Any) -> Dict[str, Any]:
    return {
        "symbol": t.symbol,
        "price": float(t.price),
        "bid": float(t.bid) if t.bid is not None else None,
        "ask": float(t.ask) if t.ask is not None else None,
        "bid_size": float(t.bid_size) if t.bid_size is not None else None,
        "ask_size": float(t.ask_size) if t.ask_size is not None else None,
        "volume_24h": float(t.volume_24h) if t.volume_24h is not None else None,
        "quote_volume_24h": float(t.quote_volume_24h) if t.quote_volume_24h is not None else None,
        "price_change_pct_24h": float(t.price_change_pct_24h) if t.price_change_pct_24h is not None else None,
        "high_24h": float(t.high_24h) if t.high_24h is not None else None,
        "low_24h": float(t.low_24h) if t.low_24h is not None else None,
        "timestamp": t.timestamp.isoformat(),
        "source": t.source,
        "is_realtime": t.is_realtime,
    }


@router.get("/ticker/{symbol}")
async def get_crypto_ticker(symbol: str, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    try:
        tick = await _feed.get_ticker(symbol)
    except CryptoFeedError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return _ticker_dict(tick)


@router.get("/klines/{symbol}")
async def get_crypto_klines(
    symbol: str,
    interval: DataFrequency = DataFrequency.HOUR,
    limit: int = Query(100, ge=1, le=1000),
    current_user=Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        bars = await _feed.get_klines(symbol, interval=interval, limit=limit)
    except CryptoFeedError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return {
        "symbol": normalize_symbol(symbol),
        "interval": interval.value,
        "bars": [
            {
                "timestamp": b.timestamp.isoformat(),
                "open": float(b.open), "high": float(b.high), "low": float(b.low),
                "close": float(b.close), "volume": b.volume,
            }
            for b in bars
        ],
        "count": len(bars),
        "source": "binance",
    }


@router.websocket("/stream")
async def crypto_stream(websocket: WebSocket, symbols: str = "BTCUSDT", token: Optional[str] = None):
    """Real-time crypto websocket.

    Connect: ``ws://host/api/v1/crypto/stream?symbols=BTCUSDT,ETHUSDT``.
    Streams live exchange ticks. Auth: pass ``token`` query param (JWT) — the
    HTTP auth dependency is not usable on websockets; unauthenticated sockets
    are rejected. No data is fabricated.
    """
    # Auth on websocket: require a valid ACCESS JWT as `token` query param.
    if not token:
        await websocket.close(code=4401)
        return
    try:
        from jose import jwt as _jwt
        from erin.api.core.config import settings
        _payload = _jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if _payload.get("type") != "access":
            raise ValueError("not an access token")
    except Exception:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    syms = [normalize_symbol(s) for s in symbols.split(",") if s.strip()]
    queue: "asyncio.Queue[Dict[str, Any]]" = asyncio.Queue()

    async def pump(sym: str):
        async for tick in _feed.stream_ticker(sym):
            await queue.put(_ticker_dict(tick))

    tasks = [asyncio.create_task(pump(s)) for s in syms]
    try:
        while True:
            item = await queue.get()
            await websocket.send_json(item)
    except WebSocketDisconnect:
        pass
    finally:
        for t in tasks:
            t.cancel()
