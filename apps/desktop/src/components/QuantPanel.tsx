import { useState } from 'react';
import { api } from '../services/api';

export function QuantPanel() {
  const [tab, setTab] = useState<'mc' | 'opt' | 'factor' | 'extra'>('mc');

  return (
    <div className="h-full overflow-auto p-3 text-sm">
      <h3 className="font-medium mb-1">Quantitative Finance</h3>
      <p className="text-xs text-base-500 mb-3">Numeric on supplied inputs; simulation ≠ prediction; not investment advice. No fabricated data.</p>
      <div className="flex gap-1 mb-3 text-xs">
        {(['mc', 'opt', 'factor', 'extra'] as const).map((t) => (
          <button key={t} className={`px-2 py-1 rounded ${tab === t ? 'bg-primary-600' : 'bg-base-800'}`} onClick={() => setTab(t)}>
            {t === 'mc' ? 'Monte Carlo' : t === 'opt' ? 'Options' : t === 'factor' ? 'Factor Model' : 'Risk/Extra'}
          </button>
        ))}
      </div>
      {tab === 'mc' && <MonteCarlo />}
      {tab === 'opt' && <Options />}
      {tab === 'factor' && <FactorModel />}
      {tab === 'extra' && <Extra />}
    </div>
  );
}

function MonteCarlo() {
  const [S0, setS0] = useState('100'); const [mu, setMu] = useState('0.05'); const [sigma, setSigma] = useState('0.2');
  const [T, setT] = useState('1'); const [nPaths, setNPaths] = useState('10000'); const [nSteps, setNSteps] = useState('252');
  const [seed, setSeed] = useState('42'); const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null); const [loading, setLoading] = useState(false);
  async function run() {
    setLoading(true); setErr(null); setRes(null);
    try {
      setRes(await api.quantMonteCarlo({ model: 'GBM', S0: +S0, mu: +mu, sigma: +sigma, time_horizon: +T, n_paths: +nPaths, n_steps: +nSteps, seed: seed ? +seed : null }));
    } catch (e: any) { setErr(e?.response?.data?.detail ? String(e.response.data.detail) : 'sim failed'); } finally { setLoading(false); }
  }
  return (
    <div className="text-sm">
      <div className="grid grid-cols-3 gap-2 mb-2">
        <F label="S0" v={S0} s={setS0} /><F label="mu" v={mu} s={setMu} /><F label="sigma" v={sigma} s={setSigma} />
        <F label="T (yrs)" v={T} s={setT} /><F label="n_paths" v={nPaths} s={setNPaths} /><F label="n_steps" v={nSteps} s={setNSteps} />
        <F label="seed" v={seed} s={setSeed} />
      </div>
      <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={run} disabled={loading}>{loading ? 'Simulating…' : 'Simulate GBM'}</button>
      {err && <div className="mt-2 text-red-400 text-xs">{err}</div>}
      {res && <div className="mt-2 text-xs font-mono space-y-1">
        <div className="text-base-400">simulation; seed={String(res.seed)}; n_paths={res.n_paths}</div>
        <R k="Terminal mean" v={res.terminal_price.mean.toFixed(3)} /><R k="Terminal std" v={res.terminal_price.std.toFixed(3)} />
        <R k="p5" v={res.terminal_price.percentiles['5']?.toFixed(3)} /><R k="p50" v={res.terminal_price.percentiles['50']?.toFixed(3)} /><R k="p95" v={res.terminal_price.percentiles['95']?.toFixed(3)} />
      </div>}
    </div>
  );
}

function Options() {
  const [type, setType] = useState('call'); const [S, setS] = useState('100'); const [K, setK] = useState('100');
  const [T, setT] = useState('1'); const [r, setR] = useState('0.05'); const [q, setQ] = useState('0'); const [sigma, setSigma] = useState('0.2');
  const [model, setModel] = useState('BSM'); const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null); const [loading, setLoading] = useState(false);
  async function run() {
    setLoading(true); setErr(null); setRes(null);
    try { setRes(await api.quantPriceOption({ option_type: type, S: +S, K: +K, T: +T, r: +r, q: +q, sigma: +sigma, model })); }
    catch (e: any) { setErr(e?.response?.data?.detail ? String(e.response.data.detail) : 'pricing failed'); } finally { setLoading(false); }
  }
  return (
    <div className="text-sm">
      <div className="grid grid-cols-4 gap-2 mb-2">
        <label className="text-xs text-base-400">Type<select className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={type} onChange={(e) => setType(e.target.value)}><option>call</option><option>put</option></select></label>
        <F label="S" v={S} s={setS} /><F label="K" v={K} s={setK} /><F label="T" v={T} s={setT} />
        <F label="r" v={r} s={setR} /><F label="q" v={q} s={setQ} /><F label="sigma" v={sigma} s={setSigma} />
        <label className="text-xs text-base-400">Model<select className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={model} onChange={(e) => setModel(e.target.value)}><option>BSM</option><option>BINOMIAL</option><option>MC</option></select></label>
      </div>
      <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={run} disabled={loading}>{loading ? 'Pricing…' : 'Price'}</button>
      {err && <div className="mt-2 text-red-400 text-xs">{err}</div>}
      {res && <div className="mt-2 text-xs font-mono space-y-1">
        <R k="Price" v={res.price.toFixed(4)} /><R k="BSM price" v={res.bsm_price.toFixed(4)} />
        <R k="delta" v={res.greeks.delta.toFixed(4)} /><R k="gamma" v={res.greeks.gamma.toFixed(4)} /><R k="vega" v={res.greeks.vega.toFixed(4)} />
        <R k="theta" v={res.greeks.theta.toFixed(4)} /><R k="rho" v={res.greeks.rho.toFixed(4)} />
      </div>}
    </div>
  );
}

function FactorModel() {
  const [asset, setAsset] = useState('0.0002,0.01,-0.005,0.008,0.012\n'.repeat(1) + '0.01');
  const [factor, setFactor] = useState('MKT\n0.0005,0.01,-0.01,0.008,0.02,0.01');
  const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null); const [loading, setLoading] = useState(false);
  async function run() {
    setLoading(true); setErr(null); setRes(null);
    try {
      const assetReturns = asset.split(/[\n,]+/).map((x) => +x.trim()).filter((x) => !Number.isNaN(x));
      const lines = factor.trim().split('\n');
      const name = (lines[0] ?? '').trim() || 'MKT';
      const factorReturns = lines.slice(1).join(',').split(',').map((x) => +x.trim()).filter((x) => !Number.isNaN(x));
      setRes(await api.quantFactorModel({ asset_returns: assetReturns, factors: { [name]: factorReturns }, method: 'OLS' }));
    } catch (e: any) { setErr(e?.response?.data?.detail ? String(e.response.data.detail) : 'regression failed'); } finally { setLoading(false); }
  }
  return (
    <div className="text-sm">
      <label className="block mb-2 text-xs text-base-400">Asset returns (csv/newline)<textarea className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded font-mono text-xs" rows={3} value={asset} onChange={(e) => setAsset(e.target.value)} /></label>
      <label className="block mb-2 text-xs text-base-400">Factor (first line=name, rest=returns)<textarea className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded font-mono text-xs" rows={3} value={factor} onChange={(e) => setFactor(e.target.value)} /></label>
      <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={run} disabled={loading}>{loading ? 'Running…' : 'Run regression'}</button>
      {err && <div className="mt-2 text-red-400 text-xs">{err}</div>}
      {res && <div className="mt-2 text-xs font-mono space-y-1">
        <R k="alpha" v={res.alpha.toFixed(5)} /><R k="R²" v={res.r_squared.toFixed(4)} /><R k="n" v={res.n_observations} />
        {Object.entries(res.betas).map(([k, v]: [string, any]) => <R key={k} k={`beta[${k}]`} v={Number(v).toFixed(4)} />)}
      </div>}
    </div>
  );
}

function F({ label, v, s }: { label: string; v: string; s: (x: string) => void }) {
  return <label className="text-xs text-base-400">{label}<input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={v} onChange={(e) => s(e.target.value)} /></label>;
}
function R({ k, v }: { k: string; v: any }) { return <div className="flex justify-between"><span className="text-base-400">{k}</span><span>{v}</span></div>; }


function Extra() {
  const [S0, setS0] = useState('100'); const [K, setK] = useState('100'); const [sigma, setSigma] = useState('0.2');
  const [kind, setKind] = useState('asian'); const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null); const [loading, setLoading] = useState(false);
  async function runExotic() {
    setLoading(true); setErr(null); setRes(null);
    try { setRes(await api.quantExoticOption({ kind, S0: +S0, K: +K, T: 1, r: 0.05, sigma: +sigma, option_type: 'call', n_paths: 20000, n_steps: 50, barrier: 120 })); }
    catch (e: any) { setErr(e?.response?.data?.detail ? String(e.response.data.detail) : 'failed'); } finally { setLoading(false); }
  }
  const [scen, setScen] = useState<any>(null);
  async function runStress() {
    setScen(await api.quantStressTest({ portfolio_weights: { A: 0.5, B: 0.5 }, portfolio_value: 100000, all_scenarios: true }).catch(() => null));
  }
  return (
    <div className="text-sm space-y-3">
      <div>
        <div className="text-xs text-base-400 mb-1">Exotic options (Monte Carlo)</div>
        <div className="grid grid-cols-4 gap-2 mb-2">
          <label className="text-xs text-base-400">Kind<select className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={kind} onChange={(e) => setKind(e.target.value)}><option>asian</option><option>barrier</option><option>american</option><option>european</option></select></label>
          <F label="S0" v={S0} s={setS0} /><F label="K" v={K} s={setK} /><F label="sigma" v={sigma} s={setSigma} />
        </div>
        <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={runExotic} disabled={loading}>{loading ? '…' : 'Price exotic'}</button>
        {err && <div className="mt-2 text-red-400 text-xs">{err}</div>}
        {res && <div className="mt-2 text-xs font-mono"><R k="Price" v={res.price.toFixed(4)} /><R k="std_error" v={res.std_error?.toFixed(4)} /></div>}
      </div>
      <div className="border-t border-base-800 pt-3">
        <div className="text-xs text-base-400 mb-1">Stress testing</div>
        <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={runStress}>Run all scenarios</button>
        {scen && <div className="mt-2 text-xs font-mono"><R k="Scenarios" v={Object.keys(scen.scenarios || {}).length} /><R k="Worst PnL" v={scen.summary?.worst_case_pnl?.toFixed(0)} /><R k="Best PnL" v={scen.summary?.best_case_pnl?.toFixed(0)} /></div>}
      </div>
      <div className="text-xs text-base-500">Also via API: /quant/factor-model/pca, /quant/var/component, /quant/var/backtest. Simulation; not advice; no fabricated data.</div>
    </div>
  );
}
