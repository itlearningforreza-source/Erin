import { useState } from 'react';
import { api } from '../services/api';

// Two-asset example; user can paste a full periods x assets matrix.
const SAMPLE = '0.01,0.02\n-0.005,0.01\n0.008,-0.01\n0.012,0.03\n-0.002,0.005';

export function OptimizationPanel() {
  const [assets, setAssets] = useState('A,B');
  const [matrix, setMatrix] = useState(SAMPLE);
  const [method, setMethod] = useState('MAX_SHARPE');
  const [ppy, setPpy] = useState('252');
  const [riskFree, setRiskFree] = useState('0.02');
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true); setError(null); setResult(null);
    try {
      const names = assets.split(',').map((x) => x.trim()).filter(Boolean);
      const returns = matrix.trim().split('\n').map((line) => line.split(',').map((x) => Number(x.trim())));
      const out = await api.optimizePortfolio({
        assets: names, returns, method, periods_per_year: Number(ppy) || 252, risk_free_rate: Number(riskFree) || 0,
      });
      setResult(out);
    } catch (e: any) {
      setError(e?.response?.data?.detail ? JSON.stringify(e.response.data.detail) : e?.message || 'optimization failed');
    } finally { setLoading(false); }
  }

  return (
    <div className="h-full overflow-auto p-3 text-sm">
      <h3 className="font-medium mb-1">Portfolio Optimization</h3>
      <p className="text-xs text-base-500 mb-3">Supplied returns only; annualized ×periods/year; not investment advice.</p>
      <label className="block mb-2"><span className="text-xs text-base-400">Assets (csv, aligned to columns)</span>
        <input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={assets} onChange={(e) => setAssets(e.target.value)} /></label>
      <label className="block mb-2"><span className="text-xs text-base-400">Returns matrix (rows=periods, cols=assets; comma + newline)</span>
        <textarea className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded font-mono text-xs" rows={5} value={matrix} onChange={(e) => setMatrix(e.target.value)} /></label>
      <div className="grid grid-cols-3 gap-2 mb-3">
        <label><span className="text-xs text-base-400">Method</span>
          <select className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={method} onChange={(e) => setMethod(e.target.value)}>
            {['MAX_SHARPE', 'MEAN_VARIANCE', 'MIN_VARIANCE', 'MAX_RETURN', 'RISK_PARITY', 'HRP', 'MAX_DIVERSIFICATION', 'MIN_CVAR', 'BLACK_LITTERMAN', 'MAX_UTILITY'].map((m) => <option key={m} value={m}>{m}</option>)}
          </select></label>
        <label><span className="text-xs text-base-400">Periods/year</span>
          <input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={ppy} onChange={(e) => setPpy(e.target.value)} /></label>
        <label><span className="text-xs text-base-400">Risk-free</span>
          <input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={riskFree} onChange={(e) => setRiskFree(e.target.value)} /></label>
      </div>
      <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={run} disabled={loading}>{loading ? 'Optimizing…' : 'Optimize'}</button>
      {error && <div className="mt-3 text-red-400 text-xs">{error}</div>}
      {result && (
        <div className="mt-3 text-xs font-mono space-y-2">
          <div className="text-base-400">success={String(result.success)}; method={result.method}; {result.annualization}</div>
          <table className="w-full"><tbody>
            {Object.entries(result.weights).map(([k, v]: [string, any]) => <tr key={k}><td>{k}</td><td className="text-right">{(Number(v) * 100).toFixed(2)}%</td></tr>)}
          </tbody></table>
          <Row k="Expected return (ann)" v={(result.expected_return_annual * 100).toFixed(2) + '%'} />
          <Row k="Expected risk (ann)" v={(result.expected_risk_annual * 100).toFixed(2) + '%'} />
          <Row k="Sharpe" v={result.sharpe_ratio.toFixed(3)} />
          <div className="text-base-500">{result.note}</div>
        </div>
      )}
    </div>
  );
}
function Row({ k, v }: { k: string; v: any }) { return <div className="flex justify-between"><span className="text-base-400">{k}</span><span>{v}</span></div>; }
