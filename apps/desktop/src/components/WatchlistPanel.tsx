import { useState, useEffect, useCallback } from 'react';
import { api } from '../services/api';

interface WatchlistItem {
  symbol: string;
  name: string;
  price: number | null;        // null = unavailable; NEVER 0 fabricated
  change: number | null;       // null = unknown (no prev close); NEVER fake 0
  changePercent: number | null;
  volume: number | null;
  lastUpdate: string | null;   // null = no timestamp; never fake `now`
  source: string | null;
  currency: string | null;
}

export function WatchlistPanel() {
  const [items, setItems] = useState<WatchlistItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [newSymbol, setNewSymbol] = useState('');

  const fetchQuotes = useCallback(async (symbols: string[]) => {
    try {
      const response = await api.getQuotes(symbols);
      // Backend returns { quotes: { SYMBOL: { symbol, bid, ask, last, volume, timestamp, source, currency } } }
      const quotes = response.quotes || {};
      return quotes;
    } catch {
      return {}; // honest: no fabricated quotes; caller shows unavailable
    }
  }, []);

  const loadWatchlist = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Use simple symbols without .US suffix
      const defaultSymbols = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM'];
      const quotes = await fetchQuotes(defaultSymbols);

      const newItems: WatchlistItem[] = defaultSymbols.map(symbol => {
        const quote = quotes[symbol];
        if (quote) {
          return {
            symbol: quote.symbol ?? symbol,
            name: quote.symbol ?? symbol,
            price: quote.last ?? null,            // not `||0`
            change: null,                         // unknown w/o prev close; not fake 0
            changePercent: null,
            volume: quote.volume ?? null,         // not `||0`
            lastUpdate: quote.timestamp ?? null,  // not fake `now`
            source: quote.source ?? null,
            currency: quote.currency ?? null,
          };
        }
        return { symbol, name: symbol, price: null, change: null, changePercent: null, volume: null, lastUpdate: null, source: 'unavailable', currency: null };
      });

      setItems(newItems);
    } catch {
      setError('Failed to load watchlist');
    } finally {
      setLoading(false);
    }
  }, [fetchQuotes]);

  const addSymbol = useCallback(async () => {
    if (!newSymbol.trim()) return;
    const symbol = newSymbol.trim().toUpperCase();
    // Remove .US suffix if present
    const cleanSymbol = symbol.replace('.US', '');
    if (items.some(item => item.symbol === cleanSymbol)) return;

    setNewSymbol('');
    await loadWatchlist();
  }, [newSymbol, items, loadWatchlist]);

  const removeSymbol = useCallback((symbol: string) => {
    setItems(prev => prev.filter(item => item.symbol !== symbol));
  }, []);

  useEffect(() => {
    loadWatchlist();
    const interval = setInterval(loadWatchlist, 30000);
    return () => clearInterval(interval);
  }, [loadWatchlist]);

  const formatChange = (change: number | null, percent: number | null) => {
    if (change == null || percent == null) return '—';
    const sign = change >= 0 ? '+' : '';
    return `${sign}${change.toFixed(2)} (${sign}${percent.toFixed(2)}%)`;
  };
  const fmtPrice = (p: number | null, ccy: string | null) => p == null ? '—' : `${ccy ? ccy + ' ' : ''}${p.toFixed(2)}`;
  const fmtVol = (v: number | null) => v == null ? '—' : (v >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : String(v));
  const exportCsv = () => {
    const rows = ['symbol,name,price,currency,change,changePercent,volume,lastUpdate,source',
      ...items.map(i => `${i.symbol},${i.name},${i.price ?? ''},${i.currency ?? ''},${i.change ?? ''},${i.changePercent ?? ''},${i.volume ?? ''},${i.lastUpdate ?? ''},${i.source ?? ''}`)];
    const blob = new Blob([rows.join('\n')], { type: 'text/csv' }); const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = 'erin-watchlist.csv'; a.click(); URL.revokeObjectURL(url);
  };

  const renderItem = (item: WatchlistItem) => (
    <div key={item.symbol} className="flex items-center justify-between p-2 bg-base-800 rounded hover:bg-base-700/50 transition-colors">
      <div className="flex items-center gap-3 min-w-0">
        <span className="font-mono font-medium text-sm truncate max-w-[100px]">{item.symbol}</span>
        <span className="text-xs text-base-500 truncate max-w-[120px]">{item.name}</span>
      </div>
      <div className="flex items-center gap-4 text-right">
        <span className="font-mono text-sm">{fmtPrice(item.price, item.currency)}</span>
        <span className="font-mono text-sm"> {formatChange(item.change, item.changePercent)}</span>
        <span className="text-xs text-base-500 font-mono">Vol: {fmtVol(item.volume)}</span>
        <span className="text-[10px] text-base-600 font-mono">{item.source ?? '—'}{item.lastUpdate ? '' : ' · no ts'}</span>
        <button onClick={() => removeSymbol(item.symbol)} className="p-1 hover:bg-base-700 rounded text-base-500 hover:text-red-400 transition-colors" aria-label="Remove from watchlist">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
        </button>
      </div>
    </div>
  );

  return (
    <div className="h-full p-4">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="font-medium">Watchlist</h3>
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={newSymbol}
            onChange={(e) => setNewSymbol(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && addSymbol()}
            placeholder="Add symbol (e.g., AAPL)"
            className="px-2 py-1 bg-base-800 border border-base-700 rounded text-sm text-base-100 placeholder-base-500 w-40"
            autoComplete="off"
          />
          <button onClick={addSymbol} disabled={!newSymbol.trim()} className="px-2 py-1 text-xs bg-primary-600 hover:bg-primary-700 rounded disabled:opacity-50">Add</button>
          <button onClick={exportCsv} disabled={!items.length} className="px-2 py-1 text-xs bg-base-800 border border-base-700 rounded disabled:opacity-50">CSV</button>
        </div>
      </div>
      
      {error && (
        <div className="mb-4 p-2 bg-danger-600/20 border border-danger-600 rounded text-sm text-danger-400">
          {error}
        </div>
      )}
      
      {loading && items.length === 0 ? (
        <div className="flex items-center justify-center h-[calc(100%-3rem)] text-base-500">
          <div className="animate-spin rounded-full h-8 w-8 border-2 border-primary-500 border-t-transparent mx-auto mb-2"></div>
          <p className="text-sm">Loading watchlist...</p>
        </div>
      ) : (
        <div className="space-y-1 overflow-y-auto h-[calc(100%-3rem)]">
          {items.length === 0 ? (
            <div className="text-center text-base-500 py-8">
              No symbols in watchlist. Add a symbol to get started.
            </div>
          ) : (
            items.map(renderItem)
          )}
        </div>
      )}
    </div>
  );
}
