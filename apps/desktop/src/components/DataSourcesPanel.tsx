import { useEffect, useState } from 'react';
import { api } from '../services/api';

// Honest data-source overview. No keys are shown; provider availability is
// only known after a real call. No fabricated coverage.
const SOURCES = [
  { name: 'Yahoo Finance (yfinance)', type: 'Stocks/ETF/FX/Crypto', realtime: 'Delayed', key: 'none', note: 'Free; delayed; not exchange-authoritative; used by API fallback.' },
  { name: 'Polygon.io', type: 'Stocks/Crypto/FX', realtime: 'Plan-dependent', key: 'POLYGON_API_KEY', note: 'Adapter implemented; real-time depends on your Polygon plan; not enabled without a key.' },
  { name: 'FRED', type: 'Economic data', realtime: 'N/A', key: 'FRED_API_KEY', note: 'Federal Reserve Economic Data; macro series.' },
  { name: 'Alpha Vantage', type: 'Stocks/FX/Crypto', realtime: 'Plan-dependent', key: 'ALPHA_VANTAGE_API_KEY', note: 'Adapter present; key required.' },
  { name: 'SEC EDGAR', type: 'Filings', realtime: 'N/A', key: 'none', note: 'Company filings; reference data.' },
  { name: 'OpenBB', type: 'Aggregator', realtime: 'Provider-dependent', key: 'optional', note: 'Optional external OpenBB install.' },
  { name: 'Binance (public)', type: 'Crypto', realtime: 'Real-time', key: 'none', note: 'Public market data + WebSocket streaming; no order placement here.' },
];

export function DataSourcesPanel() {
  const [llm, setLlm] = useState<any>(null);
  useEffect(() => { api.listLLMProviders().then(setLlm).catch(() => {}); }, []);

  return (
    <div className="h-full overflow-auto p-3 text-sm">
      <h3 className="font-medium mb-1">Data Sources</h3>
      <p className="text-xs text-base-500 mb-3">Provider availability is only confirmed by a real call. No keys are displayed. Unknown = null; no fabricated data.</p>
      <table className="w-full text-xs">
        <thead><tr className="text-base-400"><th className="text-left">Source</th><th className="text-left">Type</th><th className="text-left">Real-time</th><th className="text-left">Key</th></tr></thead>
        <tbody>
          {SOURCES.map((s) => <tr key={s.name} className="border-t border-base-800"><td className="py-1">{s.name}</td><td>{s.type}</td><td>{s.realtime}</td><td className="font-mono">{s.key}</td></tr>)}
        </tbody>
      </table>
      <div className="mt-4">
        <div className="text-xs text-base-400 mb-1">LLM providers (AI agents)</div>
        <div className="text-xs font-mono">{llm?.providers?.map((p: any) => `${p.provider_id}${p.configured ? ' ✓ configured' : ' · no key'}`).join('  ') || '—'}</div>
      </div>
      <div className="mt-4 text-xs text-base-500">Set keys in your environment / .env (never committed). Equities are delayed; only crypto (exchange) streams are real-time.</div>
    </div>
  );
}
