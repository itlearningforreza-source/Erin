import { useState } from 'react';
import { api } from '../services/api';

const SAMPLE = Array.from({ length: 60 }, (_, i) => (Math.sin(i) * 0.01 + (i % 7 === 0 ? -0.02 : 0.001)).toFixed(4)).join('\n');

export function RiskPanel() {
  const [returns, setReturns] = useState(SAMPLE);
  const [value, setValue] = useState('100000');
  const [method, setMethod] = useState('HISTORICAL');
  const [confidence, setConfidence] = useState('0.95');
  const [horizon, setHorizon] = useState('1');
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true); setError(null); setResult(null);
    try {
      const arr = returns.split(/[\n,]+/).map((x) => Number(x.trim())).filter((x) => !Number.isNaN(x));
      const out = await api.calculateVaR({
        portfolio_returns: arr, portfolio_value: Number(value) || 0, method,
        confidence_level: Number(confidence) || 0.95, horizon_days: Number(horizon) || 1,
      });
      setResult(out);
    } catch (e: any) {
      setError(e?.response?.data?.detail ? String(e.response.data.detail) : e?.message || 'VaR failed');
    } finally { setLoading(false); }
  }

  return (
    <div className="h-full overflow-auto p-3 text-sm">
      <h3 className="font-medium mb-1">Risk Analysis — VaR & Expected Shortfall</h3>
      <p className="text-xs text-base-500 mb-3">Supplied returns only; ≥30 obs; not investment advice. (Sample data below is synthetic — replace with real returns.)</p>
      <div className="grid grid-cols-4 gap-2 mb-2">
        <label><span className="text-xs text-base-400">Portfolio value</span><input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={value} onChange={(e) => setValue(e.target.value)} /></label>
        <label><span className="text-xs text-base-400">Method</span><select className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={method} onChange={(e) => setMethod(e.target.value)}>
          {['HISTORICAL', 'PARAMETRIC', 'PARAMETRIC_EWMA', 'MONTE_CARLO', 'CORNISH_FISHER', 'EXTREME_VALUE'].map((m) => <option key={m}>{m}</option>)}</select></label>
        <label><span className="text-xs text-base-400">Confidence</span><input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={confidence} onChange={(e) => setConfidence(e.target.value)} /></label>
        <label><span className="text-xs text-base-400">Horizon (days)</span><input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={horizon} onChange={(e) => setHorizon(e.target.value)} /></label>
      </div>
      <label className="block mb-2"><span className="text-xs text-base-400">Periodic returns (comma/newline separated)</span><textarea className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded font-mono text-xs" rows={5} value={returns} onChange={(e) => setReturns(e.target.value)} /></label>
      <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={run} disabled={loading}>{loading ? 'Calculating…' : 'Calculate VaR'}</button>
      {error && <div className="mt-3 text-red-400 text-xs">{error}</div>}
      {result && (
        <div className="mt-3 text-xs font-mono space-y-1">
          <Row k="VaR" v={fmt(result.var_value)} />
          <Row k="VaR %" v={(result.var_pct * 100).toFixed(2) + '%'} />
          <Row k="Expected Shortfall" v={fmt(result.es_value)} />
          <Row k="Method" v={result.method} />
          <Row k="Confidence" v={result.confidence_level} />
          <Row k="Observations" v={result.n_observations} />
          <div className="text-base-500 mt-1">{result.note}</div>
        </div>
      )}
    </div>
  );
}
function fmt(v: any) { return v == null ? '—' : Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 }); }
function Row({ k, v }: { k: string; v: any }) { return <div className="flex justify-between"><span className="text-base-400">{k}</span><span>{v}</span></div>; }
