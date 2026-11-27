"""Regression tests: no fabricated yield curve (TF-006)."""
from decimal import Decimal

import pytest

from erin.market_intel.fixed_income.analytics import YieldCurveBuilder, YieldCurveMethod


def test_empty_instruments_raise_no_dummy():
    with pytest.raises(ValueError):
        YieldCurveBuilder().build(method=YieldCurveMethod.LINEAR)


def test_linear_interpolation_from_real_instruments_no_0_04_0_002():
    b = YieldCurveBuilder()
    b.add_swap(1, Decimal("0.01"))
    b.add_swap(5, Decimal("0.02"))
    b.add_swap(10, Decimal("0.03"))
    curve = b.build(method=YieldCurveMethod.LINEAR)
    assert curve[1] == Decimal("0.01")
    assert curve[10] == Decimal("0.03")
    # no `0.04 + 0.002*tenor`
    assert curve[1] != Decimal("0.042")
    assert curve[10] != Decimal("0.060")
    # interior tenor interpolated
    assert curve[5] == Decimal("0.02")


def test_nelson_siegel_not_fabricated():
    b = YieldCurveBuilder()
    b.add_swap(1, Decimal("0.01"))
    with pytest.raises(NotImplementedError):
        b.build(method=YieldCurveMethod.NELSON_SIEGEL)


def test_forward_rate_no_default_zero():
    b = YieldCurveBuilder()
    curve = {1: Decimal("0.01"), 10: Decimal("0.03")}
    f = b.get_forward_rates(curve, 1, 10)
    assert f > Decimal("0")
    with pytest.raises(KeyError):
        b.get_forward_rates(curve, 1, 5)  # tenor2 not in curve; no fabricated 0
    with pytest.raises(ValueError):
        b.get_forward_rates(curve, 5, 1)  # tenor2 <= tenor1
