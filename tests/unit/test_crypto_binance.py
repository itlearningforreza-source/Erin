"""Crypto (Binance) feed: symbol normalize + payload parsing + honest errors."""

from decimal import Decimal

import pytest

httpx = pytest.importorskip("httpx")

from erin.market_intel.crypto import (  # noqa: E402
    BinanceCryptoFeed,
    CryptoFeedError,
    normalize_symbol,
)
from erin.market_intel.crypto.binance import (  # noqa: E402
    parse_rest_ticker,
    parse_ws_ticker,
    _quote_currency,
)


def test_normalize_symbol():
    assert normalize_symbol("BTC/USDT") == "BTCUSDT"
    assert normalize_symbol("btc-usdt") == "BTCUSDT"
    assert normalize_symbol("eth_usd") == "ETHUSD"
    assert normalize_symbol(" BTCUSDT ") == "BTCUSDT"
    assert normalize_symbol("BTC:USDT") == "BTCUSDT"


def test_quote_currency():
    assert _quote_currency("BTCUSDT") == "USDT"
    assert _quote_currency("ETHUSD") == "USD"
    assert _quote_currency("BTCBTC") == "BTC"


def test_parse_rest_ticker():
    t = parse_rest_ticker(
        "BTCUSDT",
        {
            "symbol": "BTCUSDT", "lastPrice": "50000.1", "bidPrice": "50000", "askPrice": "50000.2",
            "bidQty": "1.5", "askQty": "2.0", "volume": "1000", "quoteVolume": "50000000",
            "priceChangePercent": "1.5", "highPrice": "51000", "lowPrice": "49000",
            "closeTime": 1_700_000_000_000,
        },
    )
    assert t.symbol == "BTCUSDT"
    assert t.price == Decimal("50000.1")
    assert t.bid == Decimal("50000")
    assert t.is_realtime is True
    assert t.source == "binance"


def test_parse_rest_ticker_no_price_raises():
    with pytest.raises(CryptoFeedError):
        parse_rest_ticker("BTCUSDT", {"symbol": "BTCUSDT"})


def test_parse_ws_ticker():
    data = {
        "e": "24hrTicker", "s": "BTCUSDT", "c": "50000", "b": "49999", "a": "50001",
        "B": "1.0", "A": "1.1", "v": "100", "q": "5000000", "P": "2.0", "h": "51000", "l": "49000",
        "E": 1_700_000_000_000,
    }
    t = parse_ws_ticker(data)
    assert t is not None and t.symbol == "BTCUSDT" and t.price == Decimal("50000")
    assert parse_ws_ticker({"e": "kline"}) is None
    assert parse_ws_ticker({"e": "24hrTicker", "s": "BTCUSDT", "c": None}) is None


@pytest.mark.asyncio
async def test_get_ticker_with_mock_transport(monkeypatch):
    payload = {
        "symbol": "BTCUSDT", "lastPrice": "50000", "bidPrice": "49999", "askPrice": "50001",
        "bidQty": "1", "askQty": "1", "volume": "100", "quoteVolume": "5e6",
        "priceChangePercent": "1.0", "highPrice": "51000", "lowPrice": "49000", "closeTime": 1_700_000_000_000,
    }
    # BinanceCryptoFeed builds its own client; patch httpx.AsyncClient.
    real_client = httpx.AsyncClient
    def fake_client(*args, **kwargs):
        return real_client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=payload)), timeout=5)
    monkeypatch.setattr(httpx, "AsyncClient", fake_client)
    feed = BinanceCryptoFeed()
    t = await feed.get_ticker("BTC/USDT")
    assert t.symbol == "BTCUSDT" and t.price == Decimal("50000")


@pytest.mark.asyncio
async def test_get_ticker_http_error_raises(monkeypatch):
    real_client = httpx.AsyncClient
    def fake_client(*args, **kwargs):
        return real_client(transport=httpx.MockTransport(lambda req: httpx.Response(500, text="x")), timeout=5)
    monkeypatch.setattr(httpx, "AsyncClient", fake_client)
    feed = BinanceCryptoFeed()
    with pytest.raises(CryptoFeedError):
        await feed.get_ticker("BTCUSDT")
