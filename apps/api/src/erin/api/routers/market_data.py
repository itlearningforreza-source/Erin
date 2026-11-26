from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date, datetime
from decimal import Decimal

from erin.api.core.database import get_duckdb_db, get_sqlite_db, sqlite_transaction
from erin.api.core.config import settings
from erin.api.models import (
    AssetClass, CurrencyCode, Quote, QuoteBatch, Bar, InstrumentBase, InstrumentSearch
)
from fastapi import WebSocket

router = APIRouter(prefix="", tags=["market-data"])


async def get_real_time_quotes(symbols: List[str]) -> dict:
    """Get real-time quotes using yfinance provider."""
    try:
        import yfinance as yf
        quotes = {}
        for symbol in symbols:
            try:
                # Convert composite ticker to yfinance format (remove .US)
                yf_symbol = symbol.replace('.US', '')
                ticker = yf.Ticker(yf_symbol)
                info = ticker.info
                
                if info and 'currentPrice' in info:
                    quotes[symbol] = {
                        "symbol": symbol,
                        "bid": info.get('bid', info.get('currentPrice', 0)),
                        "ask": info.get('ask', info.get('currentPrice', 0)),
                        "last": info.get('currentPrice', info.get('regularMarketPrice', 0)),
                        "bid_size": info.get('bidSize', 0),
                        "ask_size": info.get('askSize', 0),
                        "volume": info.get('volume', info.get('regularMarketVolume', 0)),
                        "timestamp": datetime.utcnow().isoformat(),
                        "source": "yfinance",
                        "currency": "USD"
                    }
            except Exception as e:
                # Log error but continue with other symbols
                pass
        return quotes
    except Exception:
        return {}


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
    
    # Get real-time quotes from provider
    quotes = await get_real_time_quotes(symbol_list)
    
    # Fallback: if provider fails, use instrument currency
    for symbol in symbol_list:
        if symbol not in quotes and symbol in instruments:
            quotes[symbol] = {
                "symbol": symbol,
                "bid": None,
                "ask": None,
                "last": None,
                "bid_size": 0,
                "ask_size": 0,
                "volume": 0,
                "timestamp": datetime.utcnow().isoformat(),
                "source": "unavailable",
                "currency": instruments[symbol]["currency"]
            }
    
    return {"quotes": quotes}


@router.get("/{figi}/history")
async def get_quote_history(
    figi: str,
    start: date = Query(...),
    end: date = Query(...),
    interval: str = "1d",
    adjustment: str = "none",
    db = Depends(get_duckdb_db)
):
    """Get historical price data for an instrument."""
    # First try DuckDB for adjusted quotes
    query = """
        SELECT timestamp, adj_open as open, adj_high as high, adj_low as low, adj_close as close, adj_volume as volume
        FROM adjusted_quotes
        WHERE figi = ? AND timestamp >= ? AND timestamp <= ?
        ORDER BY timestamp
    """
    result = db.execute(query, [figi, start.isoformat(), end.isoformat()]).fetchall()
    
    bars = [
        {
            "time": int(row[0].timestamp()) if hasattr(row[0], 'timestamp') else row[0],
            "open": row[1],
            "high": row[2],
            "low": row[3],
            "close": row[4],
            "volume": row[5]
        }
        for row in result
    ]
    
    # If no data in DuckDB, try to fetch from yfinance
    if not bars:
        try:
            import yfinance as yf
            # Get composite ticker from figi
            with sqlite_transaction() as conn:
                cursor = conn.execute("SELECT composite_ticker FROM instruments WHERE figi = ?", (figi,))
                row = cursor.fetchone()
                if row:
                    yf_symbol = row["composite_ticker"].replace('.US', '')
                    ticker = yf.Ticker(yf_symbol)
                    hist = ticker.history(start=start, end=end, interval='1d')
                    
                    bars = []
                    for idx, row_data in hist.iterrows():
                        bars.append({
                            "time": int(idx.timestamp()),
                            "open": float(row_data['Open']),
                            "high": float(row_data['High']),
                            "low": float(row_data['Low']),
                            "close": float(row_data['Close']),
                            "volume": int(row_data['Volume'])
                        })
        except Exception:
            pass
    
    return {"symbol": figi, "interval": interval, "bars": bars}


@router.websocket("/ws/quotes")
async def websocket_quotes(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("action") == "subscribe":
                symbols = data.get("symbols", [])
                # Subscribe to quote updates
                # In real implementation, this would subscribe to a Redis pub/sub
                await websocket.send_json({"type": "subscribed", "symbols": symbols})
            elif data.get("action") == "unsubscribe":
                symbols = data.get("symbols", [])
                await websocket.send_json({"type": "unsubscribed", "symbols": symbols})
    except Exception:
        await websocket.close()
