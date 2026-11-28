import { useCallback, useEffect, useRef, useState } from 'react';
import {
  createChart, ColorType, type IChartApi, type UTCTimestamp,
  type CandlestickData, type LineData, type HistogramData,
} from 'lightweight-charts';
import { api } from '../services/api';
import { useTheme } from '../contexts/ThemeContext';

type Adjustment = 'none' | 'split' | 'total' | 'split_total' | 'all';
type ChartType = 'candlestick' | 'line' | 'area';
type Timeframe = '1M' | '3M' | '1Y' | '5Y' | 'ALL';

interface Bar { time: number; open: number | null; high: number | null; low: number | null; close: number | null; volume: number | null; }
interface CleanBar { time: UTCTimestamp; open: number; high: number; low: number; close: number; volume: number | null; }

const TF_DAYS: Record<Timeframe, number> = { '1M': 30, '3M': 90, '1Y': 365, '5Y': 1825, 'ALL': 365 * 30 };

function sma(vals: number[], n: number): (number | null)[] {
  const out: (number | null)[] = [];
  let sum = 0;
  for (let i = 0; i < vals.length; i++) {
    sum += vals[i]!;
    if (i >= n) sum -= vals[i - n]!;
    out.push(i >= n - 1 ? sum / n : null);
  }
  return out;
}
function ema(vals: number[], n: number): (number | null)[] {
  const out: (number | null)[] = [];
  const k = 2 / (n + 1);
  let prev: number | null = null;
  for (let i = 0; i < vals.length; i++) {
    if (i < n - 1) { out.push(null); continue; }
    if (prev === null) { prev = vals.slice(0, i + 1).reduce((a, b) => a + b, 0) / (i + 1); }
    else prev = vals[i]! * k + prev * (1 - k);
    out.push(prev);
  }
  return out;
}
function download(filename: string, text: string, mime = 'text/csv') {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download = filename; a.click();
  URL.revokeObjectURL(url);
}

/** Real candlestick/line/area chart + honest data + no fabrication. */
export function ChartPanel() {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const { theme } = useTheme();

  const [figi, setFigi] = useState('');
  const [symbol, setSymbol] = useState('');
  const [adjustment, setAdjustment] = useState<Adjustment>('none');
  const [chartType, setChartType] = useState<ChartType>('candlestick');
  const [timeframe, setTimeframe] = useState<Timeframe>('1Y');
  const [showSma20, setShowSma20] = useState(false);
  const [showSma50, setShowSma50] = useState(false);
  const [showEma12, setShowEma12] = useState(false);
  const [showVolume, setShowVolume] = useState(true);
  const [bars, setBars] = useState<CleanBar[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [empty, setEmpty] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [source, setSource] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [applied, setApplied] = useState<string | null>(null);

  // (re)build chart whenever data / options / theme change. No fabricated bars.
  useEffect(() => {
    const el = containerRef.current; if (!el) return;
    // NOTE: do NOT chartRef.current?.remove() here; React runs prior cleanup
    // first. Double-remove on a disposed chart throws. Cleanup nulls ref.
    const dark = theme === 'dark';
    const chart = createChart(el, {
      layout: { background: { type: ColorType.Solid, color: 'transparent' }, textColor: dark ? '#cbd5e1' : '#334155' },
      grid: { vertLines: { color: dark ? 'rgba(148,163,184,0.1)' : 'rgba(100,116,139,0.15)' }, horzLines: { color: dark ? 'rgba(148,163,184,0.1)' : 'rgba(100,116,139,0.15)' } },
      timeScale: { timeVisible: false, secondsVisible: false },
      autoSize: true,
    });
    chartRef.current = chart;

    if (bars.length) {
      let priceSeries;
      if (chartType === 'line') priceSeries = chart.addLineSeries({ color: '#38bdf8' });
      else if (chartType === 'area') priceSeries = chart.addAreaSeries({ lineColor: '#38bdf8', topColor: 'rgba(56,189,248,0.4)', bottomColor: 'rgba(56,189,248,0.02)' });
      else priceSeries = chart.addCandlestickSeries({ upColor: '#16a34a', downColor: '#dc2626', borderVisible: false, wickUpColor: '#16a34a', wickDownColor: '#dc2626' });

      if (chartType === 'line' || chartType === 'area') {
        priceSeries.setData(bars.map((b): LineData<UTCTimestamp> => ({ time: b.time, value: b.close })));
      } else {
        priceSeries.setData(bars.map((b): CandlestickData<UTCTimestamp> => ({ time: b.time, open: b.open, high: b.high, low: b.low, close: b.close })));
      }

      const closes = bars.map((b) => b.close);
      const times = bars.map((b) => b.time);
      const addOverlay = (color: string, data: (number | null)[]) => {
        const s = chart.addLineSeries({ color, lineWidth: 1, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
        s.setData(times.map((t, i) => ({ time: t, value: data[i] })).filter((p): p is { time: UTCTimestamp; value: number } => p.value != null));
      };
      if (showSma20) addOverlay('#f59e0b', sma(closes, 20));
      if (showSma50) addOverlay('#a855f7', sma(closes, 50));
      if (showEma12) addOverlay('#22c55e', ema(closes, 12));

      if (showVolume) {
        const vol = chart.addHistogramSeries({ priceScaleId: 'vol', priceFormat: { type: 'volume' }, color: '#64748b' });
        vol.setData(bars.filter((b) => b.volume != null).map((b): HistogramData<UTCTimestamp> => ({ time: b.time, value: b.volume ?? 0, color: b.close >= b.open ? 'rgba(22,163,74,0.5)' : 'rgba(220,38,38,0.5)' })));
        chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
      }
      chart.timeScale().fitContent();
    }
    return () => { chart.remove(); if (chartRef.current === chart) chartRef.current = null; };
  }, [bars, chartType, showSma20, showSma50, showEma12, showVolume, theme]);

  const load = useCallback(async () => {
    const id = (figi || symbol).trim();
    setError(null); setEmpty(null); setInfo(null); setSource(null); setWarnings([]); setApplied(null); setBars([]);
    if (!id) { setEmpty('Masukkan FIGI atau simbol. Tidak ada data yang dikarang.'); return; }
    setLoading(true);
    try {
      const end = new Date(); const start = new Date(end.getTime() - TF_DAYS[timeframe] * 24 * 3600 * 1000);
      const fmt = (d: Date) => d.toISOString().slice(0, 10);
      let targetFigi = id;
      if (!figi.trim()) {
        const res = await api.searchInstruments(id, undefined, undefined, 1);
        if (res?.items?.length) targetFigi = res.items[0].figi; else targetFigi = id; // honest disclosed yfinance fallback
      }
      const data = await api.getQuoteHistoryByFigi(targetFigi, fmt(start), fmt(end), '1d', adjustment);
      setSource(data.source ?? null); setWarnings(Array.isArray(data.warnings) ? data.warnings : []); setApplied(data.applied_adjustment ?? null);
      const clean: CleanBar[] = (data.bars ?? [])
        .filter((b: Bar) => b.open != null && b.high != null && b.low != null && b.close != null)
        .map((b: Bar): CleanBar => ({ time: Math.floor(b.time) as UTCTimestamp, open: b.open!, high: b.high!, low: b.low!, close: b.close!, volume: b.volume }));
      setBars(clean);
      if (clean.length === 0) setEmpty('Tidak ada data harga. Tidak ada bar yang dikarang.');
      else setInfo(`${clean.length} bar harian · ${data.source ?? 'sumber tidak diketahui'}`);
    } catch (e) { setError(e instanceof Error ? e.message : 'Gagal memuat data.'); setBars([]); }
    finally { setLoading(false); }
  }, [figi, symbol, adjustment, timeframe]);

  const screenshot = () => { const url = chartRef.current?.takeScreenshot().toDataURL('image/png'); if (url) { const a = document.createElement('a'); a.href = url; a.download = 'erin-chart.png'; a.click(); } };
  const exportCsv = () => {
    if (!bars.length) return;
    const rows = ['time,open,high,low,close,volume', ...bars.map((b) => `${new Date(b.time * 1000).toISOString().slice(0, 10)},${b.open},${b.high},${b.low},${b.close},${b.volume ?? ''}`)];
    download(`erin-${(figi || symbol || 'chart')}.csv`, rows.join('\n'));
  };
  const fit = () => chartRef.current?.timeScale().fitContent();

  return (
    <div className="h-full flex flex-col p-2 text-base-300">
      <div className="flex flex-wrap gap-2 items-center mb-1 text-xs">
        <input className="px-2 py-1 bg-base-800 border border-base-700 rounded w-28" placeholder="FIGI" value={figi} onChange={(e) => setFigi(e.target.value)} />
        <input className="px-2 py-1 bg-base-800 border border-base-700 rounded w-32" placeholder="atau simbol" value={symbol} onChange={(e) => setSymbol(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') load(); }} />
        <select className="px-2 py-1 bg-base-800 border border-base-700 rounded" value={adjustment} onChange={(e) => setAdjustment(e.target.value as Adjustment)}>
          <option value="none">unadjusted</option><option value="split">split</option><option value="total">total</option><option value="split_total">split+total</option>
        </select>
        <select className="px-2 py-1 bg-base-800 border border-base-700 rounded" value={timeframe} onChange={(e) => setTimeframe(e.target.value as Timeframe)}>
          {(['1M', '3M', '1Y', '5Y', 'ALL'] as Timeframe[]).map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        <button className="px-3 py-1 bg-base-800 border border-base-700 rounded hover:bg-base-700" onClick={load} disabled={loading}>{loading ? 'Memuat…' : 'Muat'}</button>
      </div>
      <div className="flex flex-wrap gap-2 items-center mb-1 text-[11px]">
        <select className="px-2 py-1 bg-base-800 border border-base-700 rounded" value={chartType} onChange={(e) => setChartType(e.target.value as ChartType)}>
          <option value="candlestick">Candlestick</option><option value="line">Line</option><option value="area">Area</option>
        </select>
        <label><input type="checkbox" checked={showSma20} onChange={(e) => setShowSma20(e.target.checked)} /> SMA20</label>
        <label><input type="checkbox" checked={showSma50} onChange={(e) => setShowSma50(e.target.checked)} /> SMA50</label>
        <label><input type="checkbox" checked={showEma12} onChange={(e) => setShowEma12(e.target.checked)} /> EMA12</label>
        <label><input type="checkbox" checked={showVolume} onChange={(e) => setShowVolume(e.target.checked)} /> Volume</label>
        <button className="px-2 py-1 bg-base-800 border border-base-700 rounded" onClick={fit}>Fit</button>
        <button className="px-2 py-1 bg-base-800 border border-base-700 rounded" onClick={screenshot} disabled={!bars.length}>PNG</button>
        <button className="px-2 py-1 bg-base-800 border border-base-700 rounded" onClick={exportCsv} disabled={!bars.length}>CSV</button>
      </div>
      <div className="text-[10px] text-base-500 mb-1">Historis harian · bukan real-time · applied: {applied ?? '—'} · source: {source ?? '—'}{warnings.length ? ` · ${warnings.join('; ')}` : ''}</div>
      {error && <div className="text-xs text-red-400 mb-1">Error: {error} <button className="underline" onClick={load}>coba lagi</button></div>}
      {empty && <div className="text-xs text-base-500 mb-1">{empty}</div>}
      {info && !empty && !error && <div className="text-[10px] text-base-500 mb-1">{info}</div>}
      <div ref={containerRef} className="flex-1 w-full min-h-0 relative" />
    </div>
  );
}
