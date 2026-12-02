"""Live trading is gated, off by default, and never sends without confirmation."""

from decimal import Decimal

import pytest

from erin.market_intel.crypto.live import BinanceLiveBroker, LiveTradingDisabled


@pytest.mark.asyncio
async def test_refuses_without_confirm(monkeypatch):
    monkeypatch.setenv("ERIN_ENABLE_LIVE_TRADING", "true")
    b = BinanceLiveBroker(api_key="k", api_secret="s", enable_live=True)
    assert b.is_armed() is True
    with pytest.raises(LiveTradingDisabled):
        await b.place_order("BTCUSDT", "BUY", Decimal("0.1"), confirm=False)


@pytest.mark.asyncio
async def test_refuses_when_not_armed(monkeypatch):
    monkeypatch.delenv("ERIN_ENABLE_LIVE_TRADING", raising=False)
    b = BinanceLiveBroker(api_key="k", api_secret="s", enable_live=True)
    assert b.is_armed() is False
    with pytest.raises(LiveTradingDisabled):
        await b.place_order("BTCUSDT", "BUY", Decimal("0.1"), confirm=True)


@pytest.mark.asyncio
async def test_refuses_without_keys(monkeypatch):
    monkeypatch.setenv("ERIN_ENABLE_LIVE_TRADING", "true")
    b = BinanceLiveBroker(api_key=None, api_secret=None, enable_live=True)
    assert b.is_armed() is False
    with pytest.raises(LiveTradingDisabled):
        await b.place_order("BTCUSDT", "BUY", Decimal("0.1"), confirm=True)
