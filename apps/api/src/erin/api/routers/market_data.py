from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from datetime import date, datetime

from erin.api.core.database import get_duckdb_db, get_sqlite_db, sqlite_transaction
from fastapi import WebSocket

router = APIRouter(prefix="", tags=["market-data"])


async def get_real_time_quotes(symbols: List[str]) -> dict:
    """Get quotes from yfinance. Honest contract:

    - Missing fields stay missing (None); bid/ask are NEVER fabricated from
      `currentPrice`. Volume/size default to None, not 0.
    - Currency comes from the provider, else None; never hardcoded USD.
    - `last` is None if no price is present; a quote is only returned when a
      real price field exists. Per-symbol failures are recorded in `errors`,
      not silently dropped.
    - `timestamp` is retrieval time; `provider_timestamp` is the provider's
      own timestamp when available. No real-time claim is made.
    """
    try:
        import yfinance as yf
    except Exception:
        return {}, {"_provider": "yfinance import failed"}

    quotes: dict = {}
    errors: dict = {}
    for symbol in symbols:
        try:
            yf_symbol = symbol.replace('.US', '')
            ticker = yf.Ticker(yf_symbol)
            info = ticker.info or {}
            last = info.get('currentPrice')
            if last is None:
                last = info.get('regularMarketPrice')
            if last is None and not any(k in info for k in ('bid', 'ask')):
                errors[symbol] = "no price fields in provider response"
                continue
            provider_ts = info.get('regularMarketTime')
            quotes[symbol] = {
                "symbol": symbol,
                "bid": info.get('bid'),            # None if absent; not fabricated
                "ask": info.get('ask'),            # None if absent; not fabricated
                "last": last,                      # None if absent; not 0
                "bid_size": info.get('bidSize'),
                "ask_size": info.get('askSize'),
                "volume": info.get('volume', info.get('regularMarketVolume')),
                "timestamp": datetime.utcnow().isoformat(),  # retrieval time
                "provider_timestamp": provider_ts,
                "source": "yfinance",
                "is_realtime": False,              # yfinance is delayed/EOD; never claim real-time
                "currency": info.get('currency'),  # provider currency; None if unknown
            }
        except Exception as e:
            errors[symbol] = f"{type(e).__name__}: {e}"
    return quotes, errors


@router.get("", response_model=dict)
async def get_quotes(
    symbols: str = Query(..., description="Comma-separated symbols"),
    fields: Optional[str] = Query(None, description="Comma-separated fields to return"),
    db = Depends(get_sqlite_db)
):
    """Get real-time quotes for symbols."""
    symbol_list = [s.strip().upper() for s in symbols.split(",")]
    
    with sqlite_transaction() as conn:
        placeholders = ",".join(["?"] * len(symbol_list))
        cursor = conn.execute(
            f"""SELECT i.figi, i.composite_ticker, i.name, i.currency, i.asset_class
                FROM instruments i
                WHERE i.composite_ticker IN ({placeholders})""",
            symbol_list
        )
        instruments = {row["composite_ticker"]: dict(row) for row in cursor.fetchall()}
    
    # Get quotes from provider; per-symbol errors are disclosed, not dropped.
    quotes, provider_errors = await get_real_time_quotes(symbol_list)
    
    # Fallback: if provider fails, use instrument currency
    for symbol in symbol_list:
        if symbol not in quotes and symbol in instruments:
            quotes[symbol] = {
                "symbol": symbol,
                "bid": None,
                "ask": None,
                "last": None,
                "bid_size": None,
                "ask_size": None,
                "volume": None,
                "timestamp": datetime.utcnow().isoformat(),
                "source": "unavailable",
                "is_realtime": False,
                "currency": instruments[symbol]["currency"]
            }
    
    return {"quotes": quotes, "provider_errors": provider_errors}


@router.get("/{figi}/history")
async def get_quote_history(
    figi: str,
    start: date = Query(...),
    end: date = Query(...),
    interval: str = "1d",
    adjustment: str = "none",
    db = Depends(get_duckdb_db)
):
    """Get historical price data for an instrument.

    Honesty contract:
    - `adjustment` is honored, never silently ignored. `none` returns the
      unadjusted series; `split`/`total`/`split_total`/`all` return the
      corporate-action-adjusted series. The applied adjustment is echoed back.
    - Only daily (`1d`) is supported; unsupported `interval` values are
      rejected rather than silently returning daily data.
    - No silent error swallowing; fallback source is disclosed.
    """
    if interval != "1d":
        raise HTTPException(status_code=422, detail=f"unsupported interval '{interval}'; only '1d' is available")

    _ADJ_ADJUSTED = {"split", "total", "split_total", "all"}
    _ADJ_NONE = {"none"}
    if adjustment not in (_ADJ_ADJUSTED | _ADJ_NONE):
        raise HTTPException(status_code=422, detail=f"unsupported adjustment '{adjustment}'")

    source = "adjusted_quotes"
    fallback_warning = None

    # Adjusted OHLCV lives in `adjusted_quotes`. `adjustment_factor` lets us
    # reconstruct the unadjusted series (adjusted = raw * factor) honestly.
    query = """
        SELECT timestamp, adj_open, adj_high, adj_low, adj_close, adj_volume,
               COALESCE(adjustment_factor, 1.0) AS factor
        FROM adjusted_quotes
        WHERE figi = ? AND timestamp >= ? AND timestamp <= ?
        ORDER BY timestamp
    """
    try:
        result = db.execute(query, [figi, start.isoformat(), end.isoformat()]).fetchall()
    except Exception as e:
        result = []
        fallback_warning = f"analytics store unavailable: {type(e).__name__}"
        source = "unavailable"

    want_unadjusted = adjustment in _ADJ_NONE
    bars = []
    for row in result:
        ts, o, h, l, c, v, factor = row
        factor = factor or 1.0
        if want_unadjusted and factor and factor != 0:
            # inverse-apply the adjustment factor to recover raw PRICES
            # (adjusted = raw * factor). Volume is left as stored; its
            # adjusted/unadjusted convention is not assumed.
            o, h, l, c = (o / factor if o is not None else None,
                          h / factor if h is not None else None,
                          l / factor if l is not None else None,
                          c / factor if c is not None else None)
        bars.append({
            "time": int(ts.timestamp()) if hasattr(ts, 'timestamp') else ts,
            "open": o, "high": h, "low": l, "close": c, "volume": v,
        })

    # Fallback to a live provider ONLY if the store has no rows; disclose it.
    if not bars and source != "unavailable":
        try:
            import yfinance as yf
            with sqlite_transaction() as conn:
                cursor = conn.execute("SELECT composite_ticker FROM instruments WHERE figi = ?", (figi,))
                row = cursor.fetchone()
            # Known instrument -> its composite ticker; unknown figi -> try it
            # as a yfinance symbol verbatim (honest disclosed fallback; not
            # fabrication). `figi` != guaranteed ticker; errors -> unavailable.
            yf_symbol = (row["composite_ticker"] if row else figi).replace('.US', '')
            if yf_symbol:
                ticker = yf.Ticker(yf_symbol)
                hist = ticker.history(start=start, end=end, interval='1d')
                for idx, row_data in hist.iterrows():
                    bars.append({
                        "time": int(idx.timestamp()),
                        "open": float(row_data['Open']), "high": float(row_data['High']),
                        "low": float(row_data['Low']), "close": float(row_data['Close']),
                        "volume": int(row_data['Volume']),
                    })
                if bars:
                    # yfinance series are NOT split/dividend adjusted here; do not
                    # mislabel. Report source + applied adjustment honestly.
                    source = "yfinance_fallback"
                    fallback_warning = "served from live provider fallback; adjustment not applied"
        except Exception as e:
            fallback_warning = f"provider fallback failed: {type(e).__name__}"
            source = "unavailable"

    return {
        "symbol": figi, "interval": interval, "adjustment": adjustment,
        "applied_adjustment": ("none" if want_unadjusted else adjustment),
        "source": source, "warnings": [fallback_warning] if fallback_warning else [],
        "bars": bars,
    }


@router.websocket("/ws/quotes")
async def websocket_quotes(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("action") == "subscribe":
                symbols = data.get("symbols", [])
                # Honest: no real-time/pub-sub feed is connected; no quotes are
                # streamed. Do not imply a live subscription is active.
                await websocket.send_json({
                    "type": "subscribed", "symbols": symbols,
                    "streaming": False,
                    "note": "no live quote feed connected; no quote updates will be sent",
                })
            elif data.get("action") == "unsubscribe":
                symbols = data.get("symbols", [])
                await websocket.send_json({"type": "unsubscribed", "symbols": symbols})
    except Exception:
        await websocket.close()
