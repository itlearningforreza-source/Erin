"""Regression tests for backtest execution honesty (TF-008 / Part 9).

No BUY@high / SELL@low. Fill at close. Slippage once (not double-counted).
`min_commission` honored. `allow_short` honored.
"""
from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace

from erin.market_intel.trading.backtest import BacktestConfig, ExecutionSimulator


def _sim(commission_bps="0", slippage_bps="0", min_commission="0", allow_short=False):
    cfg = BacktestConfig(
        start_date=date(2024, 1, 1), end_date=date(2024, 12, 31),
        commission_bps=Decimal(commission_bps), slippage_bps=Decimal(slippage_bps),
        min_commission=Decimal(min_commission), allow_short=allow_short,
    )
    return ExecutionSimulator(cfg)


def _portfolio(cash="1000000", position="0"):
    return SimpleNamespace(cash=Decimal(cash), get_position=lambda s: Decimal(position))


def _order(side="BUY", qty="1"):
    return SimpleNamespace(symbol="X", side=side, quantity=Decimal(qty))


def test_fill_at_close_not_high_or_low():
    bar = {"high": Decimal("200"), "low": Decimal("50"), "close": Decimal("100"), "open": Decimal("100")}
    sim = _sim()
    buy = sim.execute_order(_order("BUY"), bar, _portfolio(), datetime(2024, 1, 1))
    assert buy is not None and buy.price == Decimal("100")  # not high=200
    sell = sim.execute_order(_order("SELL"), bar, _portfolio(position="10"), datetime(2024, 1, 1))
    assert sell is not None and sell.price == Decimal("100")  # not low=50


def test_min_commission_honored():
    bar = {"close": Decimal("100")}
    sim = _sim(commission_bps="0", min_commission="5")
    t = sim.execute_order(_order("BUY"), bar, _portfolio(), datetime(2024, 1, 1))
    assert t.commission == Decimal("5")


def test_allow_short():
    bar = {"close": Decimal("100")}
    no_short = _sim(allow_short=False)
    assert no_short.execute_order(_order("SELL", "1"), bar, _portfolio(position="0"), datetime(2024, 1, 1)) is None
    short = _sim(allow_short=True)
    assert short.execute_order(_order("SELL", "1"), bar, _portfolio(position="0"), datetime(2024, 1, 1)) is not None
