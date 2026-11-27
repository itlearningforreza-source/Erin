"""Regression tests for DCF correctness (TF-009).

- no `max(fcff,0)` clamp
- `wacc > terminal_growth`
- `net_debt = total_debt - cash`; `EV - net_debt`, NO `+cash`
- terminal growth applied once (no double `(1+g)`)
- `terminal_ebitda = terminal-year revenue * ebitda_margin`
"""
from decimal import Decimal

import pytest

from erin.market_intel.valuation.engine import DCFEngine, DCFInputs


def _inputs(**over) -> DCFInputs:
    base = dict(
        revenue_year_0=Decimal("1000"),
        revenue_growth_years=[Decimal("0")],
        terminal_growth=Decimal("0"),
        ebitda_margin=Decimal("0.2"),
        depreciation_pct_revenue=Decimal("0"),
        capex_pct_revenue=Decimal("0"),
        nwc_pct_revenue=Decimal("0"),
        tax_rate=Decimal("0"),
        wacc=Decimal("0.1"),
        net_debt=Decimal("0"),
        cash=Decimal("0"),
        shares_outstanding=Decimal("1"),
        terminal_method="gordon",
    )
    base.update(over)
    return DCFInputs(**base)


def test_no_fcff_clamp_negative_kept():
    # force negative FCFF; ensure not clamped to zero
    r = DCFEngine().run_dcf(_inputs(ebitda_margin=Decimal("-0.5")))
    # FCFF = 1000 * -0.5 = -500; must not become 0
    assert r.fcf_projections[0]["fcf"] == Decimal("-500")
    assert r.terminal_year_fcf == Decimal("-500")


def test_wacc_must_exceed_terminal_growth():
    with pytest.raises(ValueError):
        DCFEngine().run_dcf(_inputs(wacc=Decimal("0.02"), terminal_growth=Decimal("0.05")))


def test_no_double_counting_cash_and_net_debt_convention():
    r = DCFEngine().run_dcf(_inputs(net_debt=Decimal("50"), cash=Decimal("100")))
    # EV - net_debt; NOT + cash. net_debt=total_debt-cash.
    assert r.equity_value == r.enterprise_value - Decimal("50")
    assert r.equity_value != r.enterprise_value - Decimal("50") + Decimal("100")


def test_terminal_growth_applied_once():
    r = DCFEngine().run_dcf(_inputs(terminal_growth=Decimal("0.02"), wacc=Decimal("0.1")))
    # last FCFF = 200; TV = 200*(1+0.02)/(0.1-0.02) = 2550 ; not (1+g)^2
    assert r.terminal_value == Decimal("2550")
    assert r.terminal_year_fcf == Decimal("200")


def test_terminal_ebitda_is_revenue_times_margin():
    r = DCFEngine().run_dcf(
        _inputs(terminal_method="exit_multiple", exit_multiple=Decimal("8"),
                ebitda_margin=Decimal("0.2"), revenue_growth_years=[Decimal("0.1")])
    )
    # terminal revenue = 1100; ebitda=220; TV=220*8=1760 ; not `growth*margin*revenue`
    assert r.terminal_value == Decimal("1760")
