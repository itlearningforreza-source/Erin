"""Paper trading: `_order_worker` exists (regression) + honest simulated execution."""

from datetime import datetime
from decimal import Decimal

import pytest

from erin.market_intel.trading.oms import OrderSide, OrderType
from erin.market_intel.trading.paper_trading import (
    MarketSnapshot,
    PaperTradingConfig,
    PaperTradingEngine,
    PaperTradingMode,
)


def _snap(symbol="BTCUSDT", price="50000"):
    p = Decimal(price)
    return MarketSnapshot(
        symbol=symbol, timestamp=datetime.utcnow(), bid=p, ask=p, last=p,
        bid_size=1, ask_size=1, volume=1, high=p, low=p, open=p, prev_close=p,
    )


@pytest.mark.asyncio
async def test_start_creates_worker_and_market_order_fills_on_real_price():
    cfg = PaperTradingConfig(
        mode=PaperTradingMode.SIMULATED,
        initial_capital=Decimal("100000"),
        commission_bps=Decimal("0"),
        slippage_bps=Decimal("0"),
        min_commission=Decimal("0"),
        use_real_time_data=True,  # no fabricated random-walk market
    )
    engine = PaperTradingEngine(cfg)
    await engine.start(symbols=["BTCUSDT"])  # previously crashed: missing _order_worker
    assert engine._worker_task is not None

    # Seed a real market snapshot, then place a market order, then push a price.
    engine._on_market_update(_snap("BTCUSDT", "50000"))
    order = await engine.place_order(
        symbol="BTCUSDT", side=OrderSide.BUY, quantity=Decimal("0.1"), order_type=OrderType.MARKET
    )
    engine._on_market_update(_snap("BTCUSDT", "50000"))

    assert order.id
    acct = engine.get_account()
    # 0.1 BTC bought ~5000; cash reduced; nothing fabricated.
    assert acct.cash < Decimal("100000")
    assert "BTCUSDT" in acct.positions
    await engine.stop()
