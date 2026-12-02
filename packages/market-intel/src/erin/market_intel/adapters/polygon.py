"""Polygon.io market data provider adapter.

Honest contract:
  * Requires an API key (``POLYGON_API_KEY`` or constructor arg). Without one
    every request raises :class:`ProviderNotConfigured`; nothing is fabricated.
  * HTTP/API errors raise :class:`ProviderError`. Empty results are returned as
    empty lists / omitted symbols, never invented prices.
  * Quotes are NOT marked real-time here. Polygon's own entitlements decide
    what latency you actually get; we do not claim otherwise.
  * No streaming implemented in this adapter (``supports_real_time=False``).
"""

from __future__ import annotations

import logging
from datetime import datetime, date, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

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

DEFAULT_BASE_URL = "https://api.polygon.io"


class ProviderError(RuntimeError):
    """Raised when the upstream provider returns an error or invalid data."""


class ProviderNotConfigured(ProviderError):
    """Raised when no API key is configured."""


_FREQUENCY_MAP: Dict[DataFrequency, tuple[int, str]] = {
    DataFrequency.MINUTE: (1, "minute"),
    DataFrequency.HOUR: (1, "hour"),
    DataFrequency.DAY: (1, "day"),
    DataFrequency.WEEK: (1, "week"),
    DataFrequency.MONTH: (1, "month"),
    DataFrequency.QUARTER: (1, "quarter"),
    DataFrequency.YEAR: (1, "year"),
    DataFrequency.SECOND: (1, "second"),
}


class PolygonProvider:
    """Polygon.io ``MarketDataProvider`` implementation."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        transport: Any = None,
    ):
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._transport = transport  # optional httpx transport for tests

    # -- identity -------------------------------------------------------
    @property
    def provider_id(self) -> ProviderId:
        return ProviderId.POLYGON

    @property
    def name(self) -> str:
        return "Polygon.io"

    @property
    def supported_asset_classes(self) -> List[AssetClass]:
        return [AssetClass.EQUITY, AssetClass.CRYPTO, AssetClass.FX, AssetClass.FIXED_INCOME, AssetClass.FUND]

    @property
    def supported_frequencies(self) -> List[DataFrequency]:
        return list(_FREQUENCY_MAP.keys())

    @property
    def rate_limit(self) -> Dict[str, int]:
        # Conservative default; actual limits depend on your Polygon plan.
        return {"requests_per_minute": 100, "burst": 10}

    def supports_real_time(self) -> bool:
        return False

    def requires_api_key(self) -> bool:
        return True

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key)

    # -- http -----------------------------------------------------------
    async def _get_json(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self._api_key:
            raise ProviderNotConfigured(
                "Polygon API key not configured; set POLYGON_API_KEY. No data is returned."
            )
        try:
            import httpx
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("httpx is required for the Polygon adapter") from exc

        query = dict(params or {})
        query["apiKey"] = self._api_key
        url = f"{self._base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                resp = await client.get(url, params=query)
        except httpx.HTTPError as exc:
            raise ProviderError(f"Polygon request failed: {exc}") from exc

        if resp.status_code == 401 or resp.status_code == 403:
            raise ProviderNotConfigured(f"Polygon rejected the API key (HTTP {resp.status_code}).")
        if resp.status_code == 429:
            raise ProviderError("Polygon rate limit exceeded (HTTP 429).")
        if resp.status_code >= 400:
            raise ProviderError(f"Polygon HTTP {resp.status_code}: {resp.text[:200]}")

        try:
            payload = resp.json()
        except ValueError as exc:
            raise ProviderError("Polygon returned non-JSON response.") from exc

        status = payload.get("status")
        if status == "ERROR":
            raise ProviderError(f"Polygon API error: {payload.get('error', 'unknown')}")
        return payload

    # -- MarketDataProvider --------------------------------------------
    async def health_check(self) -> bool:
        try:
            payload = await self._get_json("/v1/marketstatus/now")
            return payload.get("status") in (None, "OK") or "market" in payload
        except ProviderError as exc:
            logger.warning("Polygon health check failed: %s", exc)
            return False

    async def search_instruments(
        self,
        query: str,
        asset_class: Optional[AssetClass] = None,
        exchange: Optional[str] = None,
        limit: int = 50,
    ) -> List[InstrumentId]:
        params: Dict[str, Any] = {"search": query, "limit": max(1, min(limit, 1000)), "active": "true"}
        if exchange:
            params["exchange"] = exchange
        # Polygon market filter: stocks, crypto, fx, otc, indices
        if asset_class == AssetClass.CRYPTO:
            params["market"] = "crypto"
        elif asset_class == AssetClass.FX:
            params["market"] = "fx"
        elif asset_class == AssetClass.EQUITY:
            params["market"] = "stocks"
        payload = await self._get_json("/v3/reference/tickers", params)
        out: List[InstrumentId] = []
        for row in payload.get("results", []) or []:
            ticker = row.get("ticker")
            if not ticker:
                continue
            out.append(
                InstrumentId(
                    figi=row.get("composite_figi") or row.get("share_class_figi") or f"POLYGON_{ticker}",
                    composite_ticker=ticker,
                    provider_symbol=ticker,
                )
            )
        return out

    async def get_instrument(self, instrument_id: InstrumentId) -> Optional[Dict[str, Any]]:
        symbol = instrument_id.provider_symbol or instrument_id.composite_ticker
        if not symbol:
            return None
        try:
            payload = await self._get_json(f"/v3/reference/tickers/{symbol}")
        except ProviderError as exc:
            logger.warning("Polygon get_instrument failed for %s: %s", symbol, exc)
            return None
        return payload.get("results")

    async def get_quotes(
        self, symbols: List[str], fields: Optional[List[str]] = None
    ) -> Dict[str, Quote]:
        out: Dict[str, Quote] = {}
        for symbol in symbols:
            sym = symbol.strip().upper()
            if not sym:
                continue
            try:
                payload = await self._get_json(f"/v2/snapshot/locale/us/markets/stocks/tickers/{sym}")
            except ProviderError as exc:
                logger.warning("Polygon quote failed for %s: %s", sym, exc)
                continue  # omit symbol; never fabricate
            ticker = payload.get("ticker") or {}
            snap = self._snapshot_to_quote(sym, ticker)
            if snap is not None:
                out[sym] = snap
        return out

    def _snapshot_to_quote(self, symbol: str, ticker: Dict[str, Any]) -> Optional[Quote]:
        def _dec(v: Any) -> Optional[Decimal]:
            try:
                if v is None:
                    return None
                return Decimal(str(v))
            except (ValueError, ArithmeticError):
                return None

        last_trade = ticker.get("lastTrade") or {}
        last_quote = ticker.get("lastQuote") or {}
        day = ticker.get("day") or {}
        updated_ns = ticker.get("updated")
        ts = self._ns_to_dt(updated_ns) or datetime.now(timezone.utc)
        currency = (ticker.get("currency") or "USD").upper()

        # NOTE: `todaysChangePerc` is a percentage, NOT a price; never used as `last`.
        last_price = _dec(last_trade.get("p")) or _dec(day.get("c"))
        if last_price is None and not last_quote:
            return None

        def _price(v: Optional[Decimal]) -> Optional[Price]:
            if v is None:
                return None
            return Price(value=v, currency=currency, timestamp=ts, source=ProviderId.POLYGON)

        instrument = InstrumentId(figi=f"POLYGON_{symbol}", composite_ticker=symbol, provider_symbol=symbol)
        return Quote(
            instrument_id=instrument,
            bid=_price(_dec(last_quote.get("p"))),
            ask=_price(_dec(last_quote.get("P"))),
            last=_price(last_price),
            bid_size=int(last_quote.get("s")) if last_quote.get("s") is not None else None,
            ask_size=int(last_quote.get("S")) if last_quote.get("S") is not None else None,
            volume=int(day.get("v")) if day.get("v") is not None else None,
            timestamp=ts,
            source=ProviderId.POLYGON,
        )

    @staticmethod
    def _ns_to_dt(ns: Any) -> Optional[datetime]:
        try:
            if ns is None:
                return None
            n = int(ns)
            # Polygon uses nanoseconds; tolerate ms/s too.
            if n > 10**18:
                return datetime.fromtimestamp(n / 1e9, tz=timezone.utc)
            if n > 10**14:
                return datetime.fromtimestamp(n / 1e6, tz=timezone.utc)
            if n > 10**11:
                return datetime.fromtimestamp(n / 1e3, tz=timezone.utc)
            return datetime.fromtimestamp(n, tz=timezone.utc)
        except (ValueError, OSError, OverflowError):
            return None

    async def get_history(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        frequency: DataFrequency = DataFrequency.DAY,
        adjustment: str = "none",
    ) -> List[Bar]:
        sym = symbol.strip().upper()
        mult, timespan = _FREQUENCY_MAP.get(frequency, (1, "day"))
        from_str = _to_date_str(start)
        to_str = _to_date_str(end)
        adjusted = "false" if adjustment in ("none", "", None) else "true"
        params = {"adjusted": adjusted, "sort": "asc", "limit": 50000}
        payload = await self._get_json(
            f"/v2/aggs/ticker/{sym}/range/{mult}/{timespan}/{from_str}/{to_str}", params
        )
        bars: List[Bar] = []
        instrument = InstrumentId(figi=f"POLYGON_{sym}", composite_ticker=sym, provider_symbol=sym)
        for row in payload.get("results", []) or []:
            try:
                bars.append(
                    Bar(
                        instrument_id=instrument,
                        timestamp=self._ns_to_dt(row.get("t")) or datetime.now(timezone.utc),
                        open=Decimal(str(row["o"])),
                        high=Decimal(str(row["h"])),
                        low=Decimal(str(row["l"])),
                        close=Decimal(str(row["c"])),
                        volume=int(row.get("v") or 0),
                        frequency=frequency,
                        source=ProviderId.POLYGON,
                        adjustment=adjustment or "none",
                    )
                )
            except (KeyError, ValueError, ArithmeticError) as exc:
                logger.warning("Skipping malformed Polygon aggregate row: %s", exc)
                continue
        return bars

    async def get_calendar(self, exchange: str, year: int) -> MarketCalendar:
        raise NotImplementedError(
            "Polygon market calendar is not wired in this adapter; no fabricated calendar."
        )


def _to_date_str(dt: datetime) -> str:
    if isinstance(dt, datetime):
        return dt.date().isoformat()
    if isinstance(dt, date):
        return dt.isoformat()
    return str(dt)
