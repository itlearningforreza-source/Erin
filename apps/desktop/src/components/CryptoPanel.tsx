import { useEffect, useRef, useState } from 'react';
import { api } from '../services/api';

export function CryptoPanel() {
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [ticker, setTicker] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [paperId, setPaperId] = useState<string | null>(null);
  const [account, setAccount] = useState<any>(null);
  const [qty, setQty] = useState('0.01');
  const [positions, setPositions] = useState<any>(null);
  const [orders, setOrders] = useState<any>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const symRef = useRef(symbol);
  symRef.current = symbol;

  async function refresh() {
    setLoading(true); setError(null);
    try {
      const t = await api.getCryptoTicker(symbol);
      setTicker(t);
      // feed real price into paper account
      if (paperId) {
        await api.pushPaperPrice(paperId, { symbol: t.symbol, price: t.price, bid: t.bid ?? t.price, ask: t.ask ?? t.price });
        setAccount(await api.getPaperAccount(paperId));
      }
    } catch (e: any) {
      setError(e?.response?.data?.detail ? String(e.response.data.detail) : e?.message || 'feed error (no fabricated data shown)');
    } finally { setLoading(false); }
  }

  useEffect(() => { refresh(); /* eslint-disable-next-line */ }, []);

  async function startPaper() {
    try {
      const r = await api.createPaperAccount({ name: 'Crypto paper', initial_capital: 100000, symbols: [symRef.current] });
      setPaperId(r.account_id); setAccount(r.account); setNotice('Paper account created. No real money; no live orders.');
      if (ticker) await api.pushPaperPrice(r.account_id, { symbol: ticker.symbol, price: ticker.price, bid: ticker.bid ?? ticker.price, ask: ticker.ask ?? ticker.price });
    } catch (e: any) { setNotice(e?.response?.data?.detail ? String(e.response.data.detail) : 'paper start failed'); }
  }

  async function place(side: 'BUY' | 'SELL') {
    if (!paperId || !ticker) return;
    try {
      await api.pushPaperPrice(paperId, { symbol: ticker.symbol, price: ticker.price, bid: ticker.bid ?? ticker.price, ask: ticker.ask ?? ticker.price });
      await api.placePaperOrder(paperId, { symbol: ticker.symbol, side, quantity: Number(qty) || 0, order_type: 'MARKET' });
      await api.pushPaperPrice(paperId, { symbol: ticker.symbol, price: ticker.price, bid: ticker.bid ?? ticker.price, ask: ticker.ask ?? ticker.price });
      setAccount(await api.getPaperAccount(paperId));
      setPositions(await api.getPaperPositions(paperId));
      setOrders(await api.getPaperOrders(paperId));
    } catch (e: any) { setNotice(e?.response?.data?.detail ? String(e.response.data.detail) : 'order failed'); }
  }

  return (
    <div className="h-full overflow-auto p-3 text-sm">
      <div className="flex items-center gap-2 mb-1">
        <h3 className="font-medium">Crypto — Real-time + Paper Trading</h3>
      </div>
      <p className="text-xs text-base-500 mb-3">Live exchange data (Binance public; no fabricated ticks). Paper trading simulates execution only — no real orders, no real money.</p>
      <div className="flex gap-2 mb-3">
        <input className="flex-1 p-1.5 bg-base-800 border border-base-700 rounded" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} placeholder="BTCUSDT" />
        <button className="px-3 py-1.5 bg-base-800 border border-base-700 rounded" onClick={refresh} disabled={loading}>{loading ? '…' : 'Refresh'}</button>
      </div>
      {error && <div className="text-red-400 text-xs mb-2">{error}</div>}
      {ticker && (
        <div className="text-xs font-mono space-y-1 mb-3 border border-base-800 rounded p-2">
          <Row k="Symbol" v={ticker.symbol} /><Row k="Price" v={ticker.price} />
          <Row k="Bid" v={ticker.bid ?? '—'} /><Row k="Ask" v={ticker.ask ?? '—'} />
          <Row k="24h vol" v={ticker.volume_24h ?? '—'} /><Row k="24h %" v={ticker.price_change_pct_24h ?? '—'} />
          <Row k="Source" v={ticker.source} /><Row k="Realtime" v={String(ticker.is_realtime)} />
        </div>
      )}
      <div className="border-t border-base-800 pt-3">
        <div className="text-xs text-base-400 mb-2">PAPER TRADING (no live orders)</div>
        {!paperId ? <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={startPaper}>Start paper account</button> : (
          <div className="space-y-2">
            <div className="flex gap-2 items-center">
              <label className="text-xs text-base-400">Qty</label>
              <input className="w-24 p-1.5 bg-base-800 border border-base-700 rounded" value={qty} onChange={(e) => setQty(e.target.value)} />
              <button className="px-3 py-1.5 bg-green-700 rounded" onClick={() => place('BUY')}>Buy</button>
              <button className="px-3 py-1.5 bg-red-700 rounded" onClick={() => place('SELL')}>Sell</button>
            </div>
            {account && <div className="text-xs font-mono space-y-1">
              <Row k="Cash" v={fmt(account.cash)} /><Row k="Equity" v={fmt(account.equity)} />
              <Row k="Realized PnL" v={fmt(account.realized_pnl)} /><Row k="Unrealized PnL" v={fmt(account.unrealized_pnl)} />
              <Row k="Positions" v={account.positions_count} /><Row k="Open orders" v={account.open_orders_count} />
            </div>}
            {notice && <div className="text-xs text-base-400">{notice}</div>}
            {orders?.open_orders?.length ? <div className="text-xs text-base-500">Open orders: {orders.open_orders.length}</div> : null}
            {positions?.count ? <div className="text-xs text-base-500">Held positions: {positions.count}</div> : null}
          </div>
        )}
      </div>
    </div>
  );
}
function fmt(v: any) { return v == null ? '—' : Number(v).toLocaleString(undefined, { maximumFractionDigits: 4 }); }
function Row({ k, v }: { k: string; v: any }) { return <div className="flex justify-between"><span className="text-base-400">{k}</span><span>{v}</span></div>; }
