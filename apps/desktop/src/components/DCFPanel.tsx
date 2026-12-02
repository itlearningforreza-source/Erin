import { useState } from 'react';
import { api } from '../services/api';

const num = (s: string, d = 0) => (s.trim() === '' ? d : Number(s));

export function DCFPanel() {
  const [revenue0, setRevenue0] = useState('1000');
  const [growth, setGrowth] = useState('0.10,0.08,0.06,0.05,0.04');
  const [terminalGrowth, setTerminalGrowth] = useState('0.025');
  const [ebitdaMargin, setEbitdaMargin] = useState('0.20');
  const [depPct, setDepPct] = useState('0.03');
  const [capexPct, setCapexPct] = useState('0.04');
  const [nwcPct, setNwcPct] = useState('0.02');
  const [taxRate, setTaxRate] = useState('0.21');
  const [wacc, setWacc] = useState('0.09');
  const [netDebt, setNetDebt] = useState('200');
  const [shares, setShares] = useState('100');
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true); setError(null); setResult(null);
    try {
      const growthYears = growth.split(',').map((x) => Number(x.trim())).filter((x) => !Number.isNaN(x));
      const out = await api.runDCF({
        revenue_year_0: num(revenue0),
        revenue_growth_years: growthYears,
        terminal_growth: num(terminalGrowth),
        ebitda_margin: num(ebitdaMargin),
        depreciation_pct_revenue: num(depPct),
        capex_pct_revenue: num(capexPct),
        nwc_pct_revenue: num(nwcPct),
        tax_rate: num(taxRate),
        wacc: num(wacc),
        net_debt: num(netDebt),
        shares_outstanding: num(shares),
        terminal_method: 'gordon',
      });
      setResult(out);
    } catch (e: any) {
      setError(e?.response?.data?.detail ? String(e.response.data.detail) : e?.message || 'DCF failed');
    } finally { setLoading(false); }
  }

  return (
    <div className="h-full overflow-auto p-3 text-sm">
      <h3 className="font-medium mb-1">DCF Valuation (FCFF)</h3>
      <p className="text-xs text-base-500 mb-3">Deterministic; exact-decimal; no market data injected. Not investment advice.</p>
      <div className="grid grid-cols-2 gap-2 mb-3">
        <Field label="Revenue year 0" v={revenue0} s={setRevenue0} />
        <Field label="Shares outstanding" v={shares} s={setShares} />
        <Field label="Revenue growth (csv)" v={growth} s={setGrowth} wide />
        <Field label="Terminal growth" v={terminalGrowth} s={setTerminalGrowth} />
        <Field label="WACC" v={wacc} s={setWacc} />
        <Field label="EBITDA margin" v={ebitdaMargin} s={setEbitdaMargin} />
        <Field label="Dep % revenue" v={depPct} s={setDepPct} />
        <Field label="CapEx % revenue" v={capexPct} s={setCapexPct} />
        <Field label="NWC % revenue" v={nwcPct} s={setNwcPct} />
        <Field label="Tax rate" v={taxRate} s={setTaxRate} />
        <Field label="Net debt" v={netDebt} s={setNetDebt} />
      </div>
      <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={run} disabled={loading}>{loading ? 'Running…' : 'Run DCF'}</button>
      {error && <div className="mt-3 text-red-400 text-xs">{error}</div>}
      {result && (
        <div className="mt-3 space-y-1 text-xs font-mono">
          <Row k="Value per share" v={result.value_per_share} />
          <Row k="Equity value" v={result.equity_value} />
          <Row k="Enterprise value" v={result.enterprise_value} />
          <Row k="PV explicit FCF" v={result.pv_explicit_fcf} />
          <Row k="PV terminal value" v={result.pv_terminal_value} />
          <div className="text-base-500 mt-1">{result.numeric_type}; {result.provenance}</div>
        </div>
      )}
    </div>
  );
}

function Field({ label, v, s, wide }: { label: string; v: string; s: (x: string) => void; wide?: boolean }) {
  return (
    <label className={`block ${wide ? 'col-span-2' : ''}`}>
      <span className="text-xs text-base-400">{label}</span>
      <input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={v} onChange={(e) => s(e.target.value)} />
    </label>
  );
}
function Row({ k, v }: { k: string; v: any }) {
  return <div className="flex justify-between"><span className="text-base-400">{k}</span><span>{v}</span></div>;
}
