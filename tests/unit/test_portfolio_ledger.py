"""Regression tests for portfolio ledger cash handling (TF-008).

BUY must CONSUME cash (gross + commission + fees); SELL must RECEIVE cash
(gross - commission - fees). Costs applied once. No FX here.
"""
from decimal import Decimal

from erin.market_intel.portfolio.domain import (
    CashBalance,
    Portfolio,
    Transaction,
    TransactionSide,
)


def _portfolio(start_cash: str) -> Portfolio:
    return Portfolio(
        name="t",
        base_currency="USD",
        cash_balances={"USD": CashBalance(currency="USD", amount=Decimal(start_cash))},
    )


def test_buy_consumes_cash_and_costs_once():
    p = _portfolio("1000")
    p.add_transaction(
        Transaction(
            figi="X", symbol="X", side=TransactionSide.BUY,
            quantity=Decimal("1"), price=Decimal("100"), price_currency="USD",
            commission=Decimal("5"), fees=Decimal("1"),
        )
    )
    # BUY: cash -= gross + commission + fees = -(100 + 5 + 1)
    assert p.get_cash("USD").amount == Decimal("894")


def test_sell_receives_cash_minus_costs():
    p = _portfolio("1000")
    p.add_transaction(
        Transaction(
            figi="X", symbol="X", side=TransactionSide.BUY,
            quantity=Decimal("1"), price=Decimal("100"), price_currency="USD",
            commission=Decimal("0"), fees=Decimal("0"),
        )
    )
    assert p.get_cash("USD").amount == Decimal("900")
    p.add_transaction(
        Transaction(
            figi="X", symbol="X", side=TransactionSide.SELL,
            quantity=Decimal("1"), price=Decimal("110"), price_currency="USD",
            commission=Decimal("1"), fees=Decimal("1"),
        )
    )
    # SELL: cash += gross - commission - fees = +(110 - 1 - 1)
    assert p.get_cash("USD").amount == Decimal("1008")


def test_buy_then_sell_roundtrip_cash_accounting():
    p = _portfolio("1000")
    p.add_transaction(
        Transaction(figi="X", symbol="X", side=TransactionSide.BUY,
                    quantity=Decimal("2"), price=Decimal("50"), price_currency="USD",
                    commission=Decimal("2"), fees=Decimal("1"))
    )
    # -(100 + 2 + 1)
    assert p.get_cash("USD").amount == Decimal("897")
    p.add_transaction(
        Transaction(figi="X", symbol="X", side=TransactionSide.SELL,
                    quantity=Decimal("2"), price=Decimal("50"), price_currency="USD",
                    commission=Decimal("2"), fees=Decimal("1"))
    )
    # +(100 - 2 - 1)
    assert p.get_cash("USD").amount == Decimal("994")
