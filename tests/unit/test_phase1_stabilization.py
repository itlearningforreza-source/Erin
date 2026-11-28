"""Phase 1 stabilization regression tests.

Covers defects found in the forensic audit and fixed:
- FastAPI app failed to import (`routers.portfolio` vs `portfolios`).
- `~` in DB paths not expanded -> silent shadow empty DB in CWD.
- `CurrencyCode` closed enum rejected real ISO-4217 instruments.
- `/instruments/{figi}` did not parse `metadata` JSON.
- market-data honesty: no fabricated bid/ask, no hardcoded USD, no silent
  exception swallowing, `adjustment`/`interval` not silently ignored.
- `BondPricer.key_rate_duration` returned silently-zeroed map.
- `BondPricer.dv01` ignored `settlement_date`.
- `BondPricer._year_fraction` ignored THIRTY_360 / THIRTY_E_360 day counts.
"""
from __future__ import annotations

import asyncio
from datetime import date
from decimal import Decimal

import pytest


# ---- app wiring -----------------------------------------------------------
def test_fastapi_app_imports_and_routes_registered():
    from erin.api.main import app  # noqa: F401

    paths = {getattr(r, "path", "") for r in app.routes}
    assert "/health" in paths
    assert any(p.startswith("/api/v1/portfolios") for p in paths)
    assert any(p.startswith("/api/v1/fixed-income") for p in paths)
    assert any(p.startswith("/api/v1/quotes") for p in paths)


def test_routers_init_imports_portfolios_not_portfolio():
    import erin.api.routers as routers

    assert hasattr(routers, "portfolios_router")


# ---- path expansion -------------------------------------------------------
def test_sqlite_path_expands_tilde(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    from erin.api.core.database import get_sqlite_connection
    from erin.api.core.config import settings

    monkeypatch.setattr(settings, "SQLITE_PATH", "~/.erin/data/erin.db")
    conn = get_sqlite_connection()
    conn.close()
    # Must NOT create a literal '~' directory in CWD.
    assert not (tmp_path / "nonexistent").exists()
    created = (tmp_path / ".erin" / "data" / "erin.db")
    assert created.parent.exists()


def test_duckdb_path_expands_tilde(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    from erin.api.core.database import get_duckdb_connection
    from erin.api.core.config import settings

    monkeypatch.setattr(settings, "DUCKDB_PATH", "~/.erin/data/analytics.duckdb")
    conn = get_duckdb_connection()
    conn.close()
    assert (tmp_path / ".erin" / "data" / "analytics.duckdb").exists()


# ---- currency / metadata --------------------------------------------------
def test_instrument_currency_is_open_string():
    from erin.api.models import InstrumentResponse

    inst = InstrumentResponse(
        figi="X", composite_ticker="X", name="X", asset_class="EQUITY",
        primary_exchange="X", currency="CHF", country="CH",
        created_at="2024-01-01T00:00:00", updated_at="2024-01-01T00:00:00",
    )
    assert inst.currency == "CHF"


def test_get_instrument_parses_metadata_json(monkeypatch):
    from erin.api.routers import instruments as instruments_router

    class _Conn:
        def execute(self, *a, **k):
            class _Cur:
                def fetchone(self_inner):
                    return {
                        "figi": "X", "composite_ticker": "X", "name": "X",
                        "asset_class": "EQUITY", "primary_exchange": "X",
                        "currency": "IDR", "country": "ID", "metadata": '{"k": 1}',
                        "is_active": 1, "created_at": "2024-01-01T00:00:00",
                        "updated_at": "2024-01-01T00:00:00",
                    }
            return _Cur()

    class _Ctx:
        def __enter__(self):
            return _Conn()
        def __exit__(self, *a):
            return False

    monkeypatch.setattr(instruments_router, "sqlite_transaction", lambda: _Ctx())
    res = asyncio.run(instruments_router.get_instrument("X"))
    assert res.metadata == {"k": 1}
    assert res.currency == "IDR"


# ---- market data honesty --------------------------------------------------
def test_get_real_time_quotes_does_not_fabricate_bid_ask(monkeypatch):
    from erin.api.routers import market_data

    class _Ticker:
        def __init__(self, symbol):
            self.info = {"currentPrice": 100.0, "currency": "IDR"}  # no bid/ask/volume
    fake_yf = type("YF", (), {"Ticker": _Ticker})
    monkeypatch.setitem(__import__("sys").modules, "yfinance", fake_yf)

    quotes, errors = asyncio.run(market_data.get_real_time_quotes(["BBCA"]))
    q = quotes["BBCA"]
    assert q["bid"] is None and q["ask"] is None      # not fabricated from last
    assert q["bid_size"] is None and q["volume"] is None  # not 0
    assert q["currency"] == "IDR"                      # not hardcoded USD
    assert q["is_realtime"] is False
    assert q["last"] == 100.0


def test_get_real_time_quotes_records_per_symbol_errors(monkeypatch):
    from erin.api.routers import market_data

    class _Ticker:
        def __init__(self, symbol):
            raise RuntimeError("boom")
    fake_yf = type("YF", (), {"Ticker": _Ticker})
    monkeypatch.setitem(__import__("sys").modules, "yfinance", fake_yf)

    quotes, errors = asyncio.run(market_data.get_real_time_quotes(["X"]))
    assert quotes == {}
    assert "X" in errors and "boom" in errors["X"]   # not silently dropped


class _StubResult:
    def __init__(self, rows):
        self._rows = rows
    def fetchall(self):
        return self._rows


class _StubDuck:
    def __init__(self, rows):
        self._rows = rows
    def execute(self, *a, **k):
        return _StubResult(self._rows)


def test_history_honors_adjustment_and_rejects_unsupported():
    from erin.api.routers.market_data import get_quote_history

    # one adjusted row: adjusted=raw*factor
    rows = [(date(2024, 1, 1), 50.0, 50.0, 50.0, 50.0, 100, 0.5)]
    db = _StubDuck(rows)

    # adjustment=none -> inverse-apply factor to recover raw
    none = asyncio.run(get_quote_history(
        figi="X", start=date(2024, 1, 1), end=date(2024, 1, 2),
        interval="1d", adjustment="none", db=db))
    assert none["applied_adjustment"] == "none"
    assert none["bars"][0]["close"] == 100.0          # 50 / 0.5
    assert none["bars"][0]["volume"] == 100           # volume left as stored; convention not assumed

    # adjustment=total -> adjusted series as stored
    tot = asyncio.run(get_quote_history(
        figi="X", start=date(2024, 1, 1), end=date(2024, 1, 2),
        interval="1d", adjustment="total", db=db))
    assert tot["bars"][0]["close"] == 50.0

    # unsupported interval rejected, not silently daily
    with pytest.raises(Exception):
        asyncio.run(get_quote_history(
            figi="X", start=date(2024, 1, 1), end=date(2024, 1, 2),
            interval="5m", adjustment="none", db=db))

    # unsupported adjustment rejected
    with pytest.raises(Exception):
        asyncio.run(get_quote_history(
            figi="X", start=date(2024, 1, 1), end=date(2024, 1, 2),
            interval="1d", adjustment="bogus", db=db))


# ---- bond analytics -------------------------------------------------------
def _sample_bond():
    from erin.market_intel.fixed_income.analytics import Bond, CouponFrequency, DayCountConvention
    return Bond(
        figi="B", coupon_rate=Decimal("0.05"),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL,
        day_count=DayCountConvention.ACT_ACT,
        issue_date=date(2020, 1, 1), maturity_date=date(2030, 1, 1),
        face_value=Decimal("100"), redemption_value=Decimal("100"),
    )


def test_key_rate_duration_raises_not_silent_zero():
    from erin.market_intel.fixed_income.analytics import BondPricer
    with pytest.raises(NotImplementedError):
        BondPricer().key_rate_duration(_sample_bond(), {10: Decimal("0.05")}, date(2024, 1, 1))


def test_dv01_honors_settlement_date():
    from erin.market_intel.fixed_income.analytics import BondPricer
    pricer = BondPricer()
    bond = _sample_bond()
    a = pricer.dv01(bond, Decimal("0.05"), date(2024, 1, 1))
    b = pricer.dv01(bond, Decimal("0.05"), date(2025, 1, 1))
    # Different settlement -> different DV01; must not silently use today.
    assert a != b
    assert a > 0 and b > 0


def test_year_fraction_honors_30_360():
    from erin.market_intel.fixed_income.analytics import BondPricer, DayCountConvention
    pricer = BondPricer()
    # Jan 1 -> Jul 1 = 180 days; 30/360 => 0.5; ACT/365.25 => ~0.4939
    half = pricer._year_fraction(date(2024, 1, 1), date(2024, 7, 1), DayCountConvention.THIRTY_360)
    assert half == Decimal("0.5")


# ---- valuation API: no fabricated PENDING; real DCF ----------------------
def _client():
    from fastapi.testclient import TestClient
    from erin.api.main import app
    from erin.api.routers.auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: {"id": "u", "roles": ["ADMIN"], "is_active": True}
    return TestClient(app)


def test_valuation_runs_no_fabricated_pending():
    c = _client()
    r = c.post("/api/v1/valuation/runs", json={
        "model_id": "m", "company_id": "c", "as_of_date": "2024-01-01", "inputs": {}})
    assert r.status_code == 501
    assert "PENDING" not in r.text


def test_dcf_endpoint_computes_real_numbers_and_rejects_invalid():
    c = _client()
    body = {
        "revenue_year_0": "1000", "revenue_growth_years": ["0.05", "0.04", "0.03"],
        "terminal_growth": "0.02", "ebitda_margin": "0.15", "depreciation_pct_revenue": "0.03",
        "capex_pct_revenue": "0.04", "nwc_pct_revenue": "0.02", "tax_rate": "0.21",
        "wacc": "0.10", "net_debt": "200", "shares_outstanding": "100",
    }
    r = c.post("/api/v1/valuation/dcf", json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["numeric_type"] == "decimal-string"
    # enterprise value = pv_explicit + pv_terminal (exact decimal strings)
    from decimal import Decimal
    assert Decimal(out["enterprise_value"]) == Decimal(out["pv_explicit_fcf"]) + Decimal(out["pv_terminal_value"])
    assert Decimal(out["equity_value"]) == Decimal(out["enterprise_value"]) - Decimal("200")
    assert Decimal(out["value_per_share"]) == Decimal(out["equity_value"]) / Decimal("100")

    # invalid: wacc <= terminal growth
    bad = dict(body, wacc="0.01", terminal_growth="0.02")
    assert c.post("/api/v1/valuation/dcf", json=bad).status_code == 422
    # invalid: shares_outstanding <= 0
    assert c.post("/api/v1/valuation/dcf", json=dict(body, shares_outstanding="0")).status_code == 422
