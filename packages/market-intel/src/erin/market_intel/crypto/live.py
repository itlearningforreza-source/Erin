"""Live crypto order routing (Binance spot) — GATED, UNTESTED, OFF BY DEFAULT.

⚠️  SAFETY / HONESTY
This module can place REAL orders with REAL money on a real exchange. It is:
  * Disabled by default. Requires ``enable_live=True`` AND env
    ``ERIN_ENABLE_LIVE_TRADING=true`` AND a per-call ``confirm=True``.
  * Requires explicit exchange API key + secret (NEVER logged, NEVER returned).
  * NOT covered by tests against a real exchange; treat as UNVERIFIED. The
    author has not confirmed it trades correctly on a live account.
  * Not exposed in the default UI. No auto-trading. No silent execution.
  * If anything is missing it raises; it never fabricates a fill.

You are responsible for your own keys, permissions (use a restricted key),
exchange rules, and losses. Prefer paper trading first.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import uuid
from decimal import Decimal
from typing import Any, Dict, Optional

REST_BASE = "https://api.binance.com"


class LiveTradingDisabled(RuntimeError):
    """Live trading is not enabled/confirmed."""


class LiveOrderError(RuntimeError):
    """Exchange rejected or failed the order."""


class BinanceLiveBroker:
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        enable_live: bool = False,
        base_url: str = REST_BASE,
        timeout: float = 30.0,
    ):
        self._api_key = api_key or os.environ.get("BINANCE_API_KEY")
        self._api_secret = api_secret or os.environ.get("BINANCE_API_SECRET")
        self._enable_live = enable_live
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def is_armed(self) -> bool:
        env_on = os.environ.get("ERIN_ENABLE_LIVE_TRADING", "").lower() == "true"
        return bool(self._enable_live and env_on and self._api_key and self._api_secret)

    def _sign(self, query: str) -> str:
        assert self._api_secret
        return hmac.new(self._api_secret.encode(), query.encode(), hashlib.sha256).hexdigest()

    async def place_order(
        self,
        symbol: str,
        side: str,  # BUY | SELL
        quantity: Decimal,
        order_type: str = "MARKET",  # MARKET | LIMIT
        price: Optional[Decimal] = None,
        confirm: bool = False,
        client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not confirm:
            raise LiveTradingDisabled("Refusing: per-call confirm=True is required for live orders.")
        if not self.is_armed():
            raise LiveTradingDisabled(
                "Live trading disabled. Requires enable_live=True + ERIN_ENABLE_LIVE_TRADING=true + "
                "BINANCE_API_KEY + BINANCE_API_SECRET. No order sent."
            )
        try:
            import httpx
        except ImportError as exc:  # pragma: no cover
            raise LiveOrderError("httpx required") from exc

        sym = symbol.replace("/", "").replace("-", "").upper()
        params: Dict[str, str] = {
            "symbol": sym,
            "side": side.upper(),
            "type": order_type.upper(),
            "quantity": str(quantity),
            "newClientOrderId": client_order_id or uuid.uuid4().hex,
            "recvWindow": "5000",
            "timestamp": str(int(time.time() * 1000)),
        }
        if order_type.upper() == "LIMIT":
            if price is None:
                raise LiveOrderError("LIMIT order requires price.")
            params["price"] = str(price)
            params["timeInForce"] = "GTC"
        query = "&".join(f"{k}={v}" for k, v in params.items())
        signature = self._sign(query)
        url = f"{self.base_url}/api/v3/order?{query}&signature={signature}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, headers={"X-MBX-APIKEY": self._api_key})
        except httpx.HTTPError as exc:
            raise LiveOrderError(f"Binance order request failed: {exc}") from exc
        if resp.status_code >= 400:
            raise LiveOrderError(f"Binance rejected order HTTP {resp.status_code}: {resp.text[:300]}")
        try:
            return resp.json()
        except ValueError as exc:
            raise LiveOrderError("Binance returned non-JSON for order.") from exc
