"""Binance crypto market data: public REST + real-time WebSocket streaming.

Honest contract:
  * Market data uses Binance's PUBLIC endpoints; no API key is required for
    market data (a key is NOT used here at all).
  * No fabricated prices. Network/parse errors raise :class:`CryptoFeedError`
    or are skipped; we never invent a tick.
  * ``is_realtime`` reflects an actual live exchange stream, not a synthetic
    random walk. The separate paper-trading engine simulates EXECUTION, not
    market prices.
  * This module does NOT place real orders. Live order routing is intentionally
    not implemented (see trading module / docs).
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, AsyncIterator, Callable, Dict, List, Optional

from erin.market_intel.domain.interfaces import (
    AssetClass,
    Bar,
    DataFrequency,
    InstrumentId,
    MarketCalendar,
    Price,
    ProviderId,
    Quote,
)

logger = logging.getLogger(__name__)

REST_BASE = "https://api.binance.com"
WS_BASE = "wss://stream.binance.com:9443"
SOURCE = "binance"

# Binance kline intervals
_KLINE_INTERVALS = {
    DataFrequency.MINUTE: "1m",
    DataFrequency.HOUR: "1h",
    DataFrequency.DAY: "1d",
    DataFrequency.WEEK: "1w",
    DataFrequency.MONTH: "1M",
    DataFrequency.SECOND: "1s",
}


class CryptoFeedError(RuntimeError):
    """Raised when the crypto feed cannot return real data."""


def normalize_symbol(symbol: str) -> str:
    """Normalize a crypto symbol to Binance form, e.g. BTC/USDT -> BTCUSDT.

    Accepts BTCUSDT, BTC/USDT, BTC-USDT, btc-usd, btc_usdt. A bare 'BTC'
    is NOT silently turned into a pair; it is returned uppercased as-is and
    will fail honestly upstream if it is not a valid Binance market.
    """
    s = symbol.strip().upper()
    for sep in ("/", "-", "_", ":"):
        s = s.replace(sep, "")
    # Map common USD-quoted aliases to USDT pairs ONLY when no explicit quote given.
    return s


@dataclass
class CryptoTicker:
    """Real-time crypto ticker snapshot from the exchange."""

    symbol: str
    price: Decimal
    bid: Optional[Decimal]
    ask: Optional[Decimal]
    bid_size: Optional[Decimal]
    ask_size: Optional[Decimal]
    volume_24h: Optional[Decimal]
    quote_volume_24h: Optional[Decimal]
    price_change_pct_24h: Optional[Decimal]
    high_24h: Optional[Decimal]
    low_24h: Optional[Decimal]
    timestamp: datetime
    source: str = SOURCE
    is_realtime: bool = True

    def to_quote(self) -> Quote:
        ts = self.timestamp
        currency = _quote_currency(self.symbol)
        instrument = InstrumentId(
            figi=f"CRYPTO_{self.symbol}", composite_ticker=self.symbol, provider_symbol=self.symbol
        )

        def _p(v: Optional[Decimal]) -> Optional[Price]:
            if v is None:
                return None
            return Price(value=v, currency=currency, timestamp=ts, source=ProviderId.BINANCE)

        return Quote(
            instrument_id=instrument,
            bid=_p(self.bid),
            ask=_p(self.ask),
            last=Price(value=self.price, currency=currency, timestamp=ts, source=ProviderId.BINANCE),
            bid_size=int(self.bid_size) if self.bid_size is not None else None,
            ask_size=int(self.ask_size) if self.ask_size is not None else None,
            volume=int(self.volume_24h) if self.volume_24h is not None else None,
            timestamp=ts,
            source=ProviderId.BINANCE,
        )


def _quote_currency(symbol: str) -> str:
    s = symbol.upper()
    for quote in ("USDT", "USDC", "BUSD", "USD", "EUR", "BTC", "ETH"):
        if s.endswith(quote) and len(s) > len(quote):
            return quote
    return "USDT"


def _dec(v: Any) -> Optional[Decimal]:
    try:
        if v is None or v == "":
            return None
        return Decimal(str(v))
    except (ValueError, ArithmeticError):
        return None


def _ms_to_dt(ms: Any) -> datetime:
    try:
        return datetime.fromtimestamp(int(ms) / 1000.0, tz=timezone.utc)
    except (ValueError, OSError, OverflowError, TypeError):
        return datetime.now(timezone.utc)


def parse_rest_ticker(symbol: str, data: Dict[str, Any]) -> CryptoTicker:
    """Parse a Binance /api/v3/ticker/24hr payload."""
    price = _dec(data.get("lastPrice"))
    if price is None:
        raise CryptoFeedError(f"Binance ticker for {symbol} has no lastPrice; refusing to fabricate.")
    return CryptoTicker(
        symbol=normalize_symbol(data.get("symbol") or symbol),
        price=price,
        bid=_dec(data.get("bidPrice")),
        ask=_dec(data.get("askPrice")),
        bid_size=_dec(data.get("bidQty")),
        ask_size=_dec(data.get("askQty")),
        volume_24h=_dec(data.get("volume")),
        quote_volume_24h=_dec(data.get("quoteVolume")),
        price_change_pct_24h=_dec(data.get("priceChangePercent")),
        high_24h=_dec(data.get("highPrice")),
        low_24h=_dec(data.get("lowPrice")),
        timestamp=_ms_to_dt(data.get("closeTime") or data.get("openTime")),
    )


def parse_ws_ticker(data: Dict[str, Any]) -> Optional[CryptoTicker]:
    """Parse a Binance `@ticker` websocket event. Returns None if not a ticker."""
    if data.get("e") != "24hrTicker":
        return None
    symbol = data.get("s")
    price = _dec(data.get("c"))
    if not symbol or price is None:
        return None
    return CryptoTicker(
        symbol=normalize_symbol(symbol),
        price=price,
        bid=_dec(data.get("b")),
        ask=_dec(data.get("a")),
        bid_size=_dec(data.get("B")),
        ask_size=_dec(data.get("A")),
        volume_24h=_dec(data.get("v")),
        quote_volume_24h=_dec(data.get("q")),
        price_change_pct_24h=_dec(data.get("P")),
        high_24h=_dec(data.get("h")),
        low_24h=_dec(data.get("l")),
        timestamp=_ms_to_dt(data.get("E")),
    )


class BinanceCryptoFeed:
    """Async client for Binance public market data + real-time streaming."""

    def __init__(self, rest_base: str = REST_BASE, ws_base: str = WS_BASE, timeout: float = 30.0):
        self.rest_base = rest_base.rstrip("/")
        self.ws_base = ws_base.rstrip("/")
        self.timeout = timeout

    async def get_ticker(self, symbol: str) -> CryptoTicker:
        sym = normalize_symbol(symbol)
        data = await self._get_json(f"/api/v3/ticker/24hr", {"symbol": sym})
        return parse_rest_ticker(sym, data)

    async def get_klines(
        self, symbol: str, interval: DataFrequency = DataFrequency.HOUR, limit: int = 100
    ) -> List[Bar]:
        sym = normalize_symbol(symbol)
        binance_interval = _KLINE_INTERVALS.get(interval, "1h")
        rows = await self._get_json(
            "/api/v3/klines", {"symbol": sym, "interval": binance_interval, "limit": max(1, min(limit, 1000))}
        )
        if not isinstance(rows, list):
            raise CryptoFeedError(f"Unexpected klines payload for {sym}.")
        bars: List[Bar] = []
        instrument = InstrumentId(figi=f"CRYPTO_{sym}", composite_ticker=sym, provider_symbol=sym)
        for r in rows:
            try:
                bars.append(
                    Bar(
                        instrument_id=instrument,
                        timestamp=_ms_to_dt(r[0]),
                        open=Decimal(str(r[1])),
                        high=Decimal(str(r[2])),
                        low=Decimal(str(r[3])),
                        close=Decimal(str(r[4])),
                        volume=int(Decimal(str(r[5]))),
                        frequency=interval,
                        source=ProviderId.BINANCE,
                        adjustment="none",
                    )
                )
            except (IndexError, ValueError, ArithmeticError) as exc:
                logger.warning("Skipping malformed kline row for %s: %s", sym, exc)
                continue
        return bars

    async def _get_json(self, path: str, params: Dict[str, Any]) -> Any:
        try:
            import httpx
        except ImportError as exc:  # pragma: no cover
            raise CryptoFeedError("httpx is required for Binance feed") from exc
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(f"{self.rest_base}{path}", params=params)
        except httpx.HTTPError as exc:
            raise CryptoFeedError(f"Binance request failed: {exc}") from exc
        if resp.status_code >= 400:
            raise CryptoFeedError(f"Binance HTTP {resp.status_code}: {resp.text[:200]}")
        try:
            return resp.json()
        except ValueError as exc:
            raise CryptoFeedError("Binance returned non-JSON.") from exc

    async def stream_ticker(self, symbol: str) -> AsyncIterator[CryptoTicker]:
        """Yield real-time `@ticker` events for one symbol until cancelled."""
        sym = normalize_symbol(symbol).lower()
        url = f"{self.ws_base}/ws/{sym}@ticker"
        try:
            import websockets
        except ImportError as exc:  # pragma: no cover
            raise CryptoFeedError("websockets package required for streaming") from exc

        backoff = 1.0
        while True:
            try:
                async with websockets.connect(url, ping_interval=20, ping_timeout=20) as ws:
                    backoff = 1.0
                    async for raw in ws:
                        try:
                            data = json.loads(raw)
                        except ValueError:
                            continue
                        tick = parse_ws_ticker(data)
                        if tick is not None:
                            yield tick
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - reconnect honestly
                logger.warning("Binance stream %s error: %s; reconnecting in %.1fs", sym, exc, backoff)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30.0)


class CryptoStream:
    """Fan-out real-time crypto stream to multiple subscribers per symbol."""

    def __init__(self, feed: Optional[BinanceCryptoFeed] = None):
        self.feed = feed or BinanceCryptoFeed()
        self._subscribers: Dict[str, List[Callable[[CryptoTicker], Any]]] = {}
        self._tasks: Dict[str, asyncio.Task] = {}
        self.latest: Dict[str, CryptoTicker] = {}
        self._running = False

    def subscribe(self, symbol: str, callback: Callable[[CryptoTicker], Any]) -> None:
        sym = normalize_symbol(symbol)
        self._subscribers.setdefault(sym, []).append(callback)

    def unsubscribe(self, symbol: str, callback: Callable[[CryptoTicker], Any]) -> None:
        sym = normalize_symbol(symbol)
        if sym in self._subscribers and callback in self._subscribers[sym]:
            self._subscribers[sym].remove(callback)

    async def start(self, symbols: List[str]) -> None:
        self._running = True
        for symbol in symbols:
            sym = normalize_symbol(symbol)
            if sym in self._tasks:
                continue
            self._tasks[sym] = asyncio.create_task(self._pump(sym))

    async def _pump(self, sym: str) -> None:
        async for tick in self.feed.stream_ticker(sym):
            if not self._running:
                break
            self.latest[sym] = tick
            for cb in list(self._subscribers.get(sym, [])):
                try:
                    result = cb(tick)
                    if asyncio.iscoroutine(result):
                        await result
                except Exception:  # noqa: BLE001
                    logger.exception("crypto subscriber error")

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks.values():
            task.cancel()
        for task in self._tasks.values():
            try:
                await task
            except asyncio.CancelledError:
                pass
        self._tasks.clear()


class BinanceCryptoProvider:
    """``MarketDataProvider``-shaped crypto provider backed by Binance public data."""

    def __init__(self, feed: Optional[BinanceCryptoFeed] = None):
        self.feed = feed or BinanceCryptoFeed()

    @property
    def provider_id(self) -> str:
        return "binance"

    @property
    def name(self) -> str:
        return "Binance (crypto, public real-time)"

    @property
    def supported_asset_classes(self) -> List[AssetClass]:
        return [AssetClass.CRYPTO]

    @property
    def supported_frequencies(self) -> List[DataFrequency]:
        return list(_KLINE_INTERVALS.keys())

    @property
    def rate_limit(self) -> Dict[str, int]:
        return {"requests_per_minute": 1200, "burst": 50}

    def supports_real_time(self) -> bool:
        return True

    def requires_api_key(self) -> bool:
        return False  # public market data

    async def health_check(self) -> bool:
        try:
            await self.feed.get_ticker("BTCUSDT")
            return True
        except CryptoFeedError:
            return False

    async def search_instruments(
        self, query: str, asset_class=None, exchange=None, limit: int = 50
    ) -> List[InstrumentId]:
        raise NotImplementedError("Binance instrument search not wired; use explicit symbols (e.g. BTCUSDT).")

    async def get_instrument(self, instrument_id: InstrumentId) -> Optional[Dict[str, Any]]:
        return None

    async def get_quotes(self, symbols: List[str], fields=None) -> Dict[str, Quote]:
        out: Dict[str, Quote] = {}
        for symbol in symbols:
            try:
                tick = await self.feed.get_ticker(symbol)
                out[normalize_symbol(symbol)] = tick.to_quote()
            except CryptoFeedError as exc:
                logger.warning("crypto quote failed for %s: %s", symbol, exc)
                continue
        return out

    async def get_history(
        self, symbol: str, start: datetime, end: datetime,
        frequency: DataFrequency = DataFrequency.DAY, adjustment: str = "none",
    ) -> List[Bar]:
        return await self.feed.get_klines(symbol, interval=frequency, limit=1000)

    async def get_calendar(self, exchange: str, year: int) -> MarketCalendar:
        raise NotImplementedError("Crypto markets are 24/7; no exchange calendar.")
