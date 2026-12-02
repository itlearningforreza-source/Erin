"""Crypto market data + real-time streaming + paper trading helpers."""

from erin.market_intel.crypto.binance import (
    BinanceCryptoFeed,
    BinanceCryptoProvider,
    CryptoTicker,
    CryptoStream,
    normalize_symbol,
    CryptoFeedError,
)

__all__ = [
    "BinanceCryptoFeed",
    "BinanceCryptoProvider",
    "CryptoTicker",
    "CryptoStream",
    "normalize_symbol",
    "CryptoFeedError",
]
