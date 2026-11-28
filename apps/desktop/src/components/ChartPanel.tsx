import { useCallback, useEffect, useRef, useState } from 'react';
import { createChart, ColorType, type IChartApi, type UTCTimestamp, type CandlestickData } from 'lightweight-charts';
import { api } from '../services/api';

type Adjustment = 'none' | 'split' | 'total' | 'split_total' | 'all';

interface Bar {
  time: number;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number | null;
}

interface HistoryResponse {
  symbol?: string;
  interval?: string;
  adjustment?: string;
  applied_adjustment?: string;
  source?: string;
  warnings?: string[];
  bars?: Bar[];
}

/** Real candlestick chart (lightweight-charts) backed by `/api/v1/quotes/{figi}/history`.
 *
 * Honest states; NO fabricated bars. Only `1d`. `adjustment` honored by API.
 * Unavailable/empty/provider-fallback is shown, not hidden. Not real-time.
 */
export function ChartPanel() {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const [figi, setFigi] = useState('');
  const [symbol, setSymbol] = useState('');
  const [adjustment, setAdjustment] = useState<Adjustment>('none');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [empty, setEmpty] = useState<string | null>(null);
  const [source, setSource] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [applied, setApplied] = useState<string | null>(null);

  // create chart once
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const chart = createChart(el, { autoSize: true });
    chartRef.current = chart;
    return () => { chartRef.current?.remove(); chartRef.current = null; };
  }, []);

  const load = useCallback(async () => {
    const id = (figi || symbol).trim();
    setError(null); setEmpty(null); setInfo(null); setSource(null); setWarnings([]); setApplied(null);
    if (!id) { setEmpty('Masukkan FIGI atau simbol instrumen. Tidak ada data yang dikarang.'); return; }
    setLoading(true);
    try {
      const end = new Date();
      const start = new Date(end.getTime() - 365 * 24 * 3600 * 1000);
      const fmt = (d: Date) => d.toISOString().slice(0, 10);
      let targetFigi = id;
      // Resolve symbol -> figi if needed (no fabrication; honest no-instrument).
      // If instrument isn't in the local DB, fall back to using the typed
      // symbol verbatim for a disclosed yfinance provider fallback (backend).
      if (!figi.trim()) {
        const res = await api.searchInstruments(id, undefined, undefined, 1);
        if (res?.items?.length) targetFigi = res.items[0].figi;
        else targetFigi = id; // backend will try yfinance symbol; honest source
      }
      const data: HistoryResponse = await api.getQuoteHistoryByFigi(targetFigi, fmt(start), fmt(end), '1d', adjustment);
      setSource(data.source ?? null);
      setWarnings(Array.isArray(data.warnings) ? data.warnings : []);
      setApplied(data.applied_adjustment ?? null);
      const bars = (data.bars ?? []).filter(
        (b): b is Bar & { open: number; high: number; low: number; close: number } =>
          b.open != null && b.high != null && b.low != null && b.close != null,
      );
      // rebuild a clean chart (no duplicate series, no fabricated bars)
      const el = containerRef.current;
      if (el) {
        chartRef.current?.remove();
        const chart = createChart(el, {
          layout: { background: { type: ColorType.Solid, color: 'transparent' }, textColor: '#cbd5e1' },
          grid: { vertLines: { color: 'rgba(148,163,184,0.1)' }, horzLines: { color: 'rgba(148,163,184,0.1)' } },
          timeScale: { timeVisible: false, secondsVisible: false },
          autoSize: true,
        });
        chartRef.current = chart;
        const series = chart.addCandlestickSeries();
        const candles: CandlestickData<UTCTimestamp>[] = bars.map((b) => ({
          time: (Math.floor(b.time) as UTCTimestamp),
          open: b.open, high: b.high, low: b.low, close: b.close,
        }));
        series.setData(candles);
        chart.timeScale().fitContent();
      }
      if (bars.length === 0) setEmpty('Tidak ada data harga untuk periode ini. Tidak ada bar yang dikarang.');
      else setInfo(`${bars.length} bar harian (${data.source ?? 'sumber tidak diketahui'})`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Gagal memuat data harga.');
      // honest: no fabricated fallback bars
    } finally {
      setLoading(false);
    }
  }, [figi, symbol, adjustment]);

  return (
    <div className="h-full flex flex-col p-2 text-base-300">
      <div className="flex flex-wrap gap-2 items-center mb-2 text-xs">
        <input
          className="px-2 py-1 bg-base-800 border border-base-700 rounded w-32"
          placeholder="FIGI"
          value={figi}
          onChange={(e) => setFigi(e.target.value)}
        />
        <input
          className="px-2 py-1 bg-base-800 border border-base-700 rounded w-32"
          placeholder="atau simbol (mis. BBCA)"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
        />
        <select
          className="px-2 py-1 bg-base-800 border border-base-700 rounded"
          value={adjustment}
          onChange={(e) => setAdjustment(e.target.value as Adjustment)}
        >
          <option value="none">unadjusted</option>
          <option value="split">split</option>
          <option value="total">total</option>
          <option value="split_total">split+total</option>
        </select>
        <button className="px-3 py-1 bg-base-800 border border-base-700 rounded hover:bg-base-700" onClick={load} disabled={loading}>
          {loading ? 'Memuat…' : 'Muat'}
        </button>
      </div>

      <div className="text-[10px] text-base-500 mb-1">
        Historis harian · bukan real-time · <span>applied: {applied ?? '—'}</span> · <span>source: {source ?? '—'}</span>
        {warnings.length > 0 && <span className="text-amber-400"> · {warnings.join('; ')}</span>}
      </div>

      {error && <div className="text-xs text-red-400 mb-1">Error: {error}</div>}
      {empty && <div className="text-xs text-base-500 mb-1">{empty}</div>}
      {info && !empty && !error && <div className="text-[10px] text-base-500 mb-1">{info}</div>}

      <div ref={containerRef} className="flex-1 w-full min-h-0 relative" />
      {!figi && !symbol && (
        <div className="absolute inset-x-2 bottom-2 text-center text-xs text-base-600 pointer-events-none">
          Tidak ada data fabrikasi. Isi FIGI/simbol lalu Muat. Data `yfinance` delayed bila tersedia.
        </div>
      )}
    </div>
  );
}
