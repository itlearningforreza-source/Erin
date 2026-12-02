"""Polygon adapter: parsing + honest error behavior. No network."""

import pytest

httpx = pytest.importorskip("httpx")

from erin.market_intel.adapters.polygon import (  # noqa: E402
    PolygonProvider,
    ProviderNotConfigured,
    ProviderError,
    _to_date_str,
)
from erin.market_intel.domain.interfaces import DataFrequency, InstrumentId, ProviderId  # noqa: E402


def test_provider_identity_and_key_requirement():
    p = PolygonProvider(api_key="k")
    assert p.provider_id == ProviderId.POLYGON
    assert p.requires_api_key() is True
    assert p.supports_real_time() is False
    assert p.is_configured is True
    assert PolygonProvider(api_key=None).is_configured is False


def test_no_api_key_raises_not_configured():
    p = PolygonProvider(api_key=None)
    with pytest.raises(ProviderNotConfigured):
        import asyncio
        asyncio.run(p.get_history("AAPL", __import__("datetime").datetime(2024, 1, 1), __import__("datetime").datetime(2024, 2, 1)))


def test_snapshot_to_quote_honest_nulls():
    p = PolygonProvider(api_key="k")
    q = p._snapshot_to_quote(
        "AAPL",
        {
            "lastTrade": {"p": 190.5, "s": 100},
            "lastQuote": {"p": 190.4, "P": 190.6, "s": 10, "S": 12},
            "day": {"c": 191.0, "v": 123456},
            "updated": 1_700_000_000_000_000_000,
            "currency": "USD",
        },
    )
    assert q is not None
    assert float(q.last.value) == 190.5
    assert float(q.bid.value) == 190.4
    assert float(q.ask.value) == 190.6
    assert q.source == ProviderId.POLYGON
    assert q.instrument_id.provider_symbol == "AAPL"


def test_snapshot_no_price_returns_none():
    p = PolygonProvider(api_key="k")
    # No lastTrade, no day.close, no lastQuote -> None (never fabricate)
    assert p._snapshot_to_quote("AAPL", {"day": {}}) is None


def test_to_date_str():
    import datetime as dt
    assert _to_date_str(dt.datetime(2024, 3, 5, 12, 0, 0)) == "2024-03-05"
    assert _to_date_str(dt.date(2024, 3, 5)) == "2024-03-05"


def test_ns_to_dt_scales():
    p = PolygonProvider(api_key="k")
    assert p._ns_to_dt(1_700_000_000_000_000_000).year == 2023
    assert p._ns_to_dt(1_700_000_000_000).year == 2023
    assert p._ns_to_dt(None) is None
    assert p._ns_to_dt("bad") is None


@pytest.mark.asyncio
async def test_get_history_parses_aggregates_with_mock_transport():
    payload = {
        "status": "OK",
        "results": [
            {"t": 1_700_000_000_000, "o": 10, "h": 12, "l": 9, "c": 11, "v": 1000},
            {"t": 1_700_086_400_000, "o": 11, "h": 13, "l": 10, "c": 12, "v": 2000},
        ],
    }
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json=payload))
    p = PolygonProvider(api_key="k", transport=transport)
    import datetime as dt
    bars = await p.get_history("aapl", dt.datetime(2023, 11, 1), dt.datetime(2023, 11, 20), DataFrequency.DAY, "none")
    assert len(bars) == 2
    assert float(bars[0].close) == 11
    assert bars[0].source == ProviderId.POLYGON
    assert bars[0].adjustment == "none"


@pytest.mark.asyncio
async def test_http_error_raises_provider_error():
    transport = httpx.MockTransport(lambda req: httpx.Response(500, text="boom"))
    p = PolygonProvider(api_key="k", transport=transport)
    import datetime as dt
    with pytest.raises(ProviderError):
        await p.get_history("AAPL", dt.datetime(2023, 11, 1), dt.datetime(2023, 11, 20))
