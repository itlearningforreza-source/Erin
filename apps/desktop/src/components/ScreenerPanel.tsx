import { useState, useEffect, useCallback } from 'react';
import { api } from '../services/api';
import { cn } from '../utils/cn';

interface Filter {
  id: string;
  field: string;
  operator: string;
  value: string | number;
  label: string;
}

interface FilterGroup {
  id: string;
  logic: 'AND' | 'OR';
  filters: Filter[];
}

interface ScreenerResult {
  symbol: string;
  name: string;
  price: number;
  change: number;
  changePercent: number;
  volume: number;
  marketCap: number;
  peRatio: number;
  pbRatio: number;
  dividendYield: number;
  roe: number;
  roa: number;
  roic: number;
  debtToEquity: number;
  currentRatio: number;
  grossMargin: number;
  operatingMargin: number;
  netMargin: number;
}

export function ScreenerPanel() {
  const [filterGroups, setFilterGroups] = useState<FilterGroup[]>([
    { id: 'group-1', logic: 'AND', filters: [] },
  ]);
  const [results, setResults] = useState<ScreenerResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedScreens, setSavedScreens] = useState<string[]>([]);
  const [showSavedScreens, setShowSavedScreens] = useState(false);

  const availableFields = [
    { key: 'marketCap', label: 'Market Cap', type: 'number' as const },
    { key: 'peRatio', label: 'P/E Ratio', type: 'number' as const },
    { key: 'pbRatio', label: 'P/B Ratio', type: 'number' as const },
    { key: 'dividendYield', label: 'Dividend Yield', type: 'number' as const },
    { key: 'roe', label: 'ROE', type: 'number' as const },
    { key: 'roa', label: 'ROA', type: 'number' as const },
    { key: 'roic', label: 'ROIC', type: 'number' as const },
    { key: 'debtToEquity', label: 'Debt/Equity', type: 'number' as const },
    { key: 'currentRatio', label: 'Current Ratio', type: 'number' as const },
    { key: 'grossMargin', label: 'Gross Margin', type: 'number' as const },
    { key: 'operatingMargin', label: 'Operating Margin', type: 'number' as const },
    { key: 'netMargin', label: 'Net Margin', type: 'number' as const },
    { key: 'price', label: 'Price', type: 'number' as const },
    { key: 'changePercent', label: 'Change %', type: 'number' as const },
    { key: 'volume', label: 'Volume', type: 'number' as const },
  ];

  const operators = [
    { value: 'gt', label: '>' },
    { value: 'gte', label: '>=' },
    { value: 'lt', label: '<' },
    { value: 'lte', label: '<=' },
    { value: 'eq', label: '=' },
    { value: 'neq', label: '!=' },
  ];

  const addFilterGroup = () => {
    setFilterGroups(prev => [...prev, { id: `group-${Date.now()}`, logic: 'AND', filters: [] }]);
  };

  const removeFilterGroup = (groupId: string) => {
    if (filterGroups.length <= 1) return;
    setFilterGroups(prev => prev.filter(g => g.id !== groupId));
  };

  const addFilter = (groupId: string) => {
    setFilterGroups(prev => prev.map(g => {
      if (g.id === groupId) {
        return { ...g, filters: [...g.filters, { id: `filter-${Date.now()}`, field: '', operator: 'gt', value: '', label: '' }] };
      }
      return g;
    }));
  };

  const removeFilter = (groupId: string, filterId: string) => {
    setFilterGroups(prev => prev.map(g => {
      if (g.id === groupId) {
        return { ...g, filters: g.filters.filter(f => f.id !== filterId) };
      }
      return g;
    }));
  };

  const updateFilter = (groupId: string, filterId: string, updates: Partial<Filter>) => {
    setFilterGroups(prev => prev.map(g => {
      if (g.id === groupId) {
        return { ...g, filters: g.filters.map(f => f.id === filterId ? { ...f, ...updates } : f) };
      }
      return g;
    }));
  };

  const runScreen = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Build query parameters for the API
      // For now, we'll use the API to get all instruments and filter client-side
      // In production, this would be a server-side query
      const response = await api.searchInstruments('', undefined, undefined, 500);
      let instruments = response.items || [];

      // Apply filters
      instruments = instruments.filter((inst: any) => {
        return filterGroups.every(group => {
          return group.filters.every(filter => {
            const fieldValue = (inst as any)[filter.field];
            if (fieldValue === undefined || fieldValue === null) return false;
            
            switch (filter.operator) {
              case 'gt': return fieldValue > filter.value;
              case 'gte': return fieldValue >= filter.value;
              case 'lt': return fieldValue < filter.value;
              case 'lte': return fieldValue <= filter.value;
              case 'eq': return fieldValue === filter.value;
              case 'neq': return fieldValue !== filter.value;
              default: return true;
            }
          });
        });
      });

      // Convert to screener results format
      const screenerResults: ScreenerResult[] = instruments.map((inst: any) => ({
        symbol: inst.composite_ticker,
        name: inst.name,
        price: 0, // Would need real-time quote
        change: 0,
        changePercent: 0,
        volume: 0,
        marketCap: 0,
        peRatio: 0,
        pbRatio: 0,
        dividendYield: 0,
        roe: 0,
        roa: 0,
        roic: 0,
        debtToEquity: 0,
        currentRatio: 0,
        grossMargin: 0,
        operatingMargin: 0,
        netMargin: 0,
      }));

      setResults(screenerResults);
    } catch (err) {
      setError('Failed to run screen');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [filterGroups]);

  const saveScreen = () => {
    const name = prompt('Enter screen name:');
    if (name) {
      const screen = { name, filterGroups, createdAt: new Date().toISOString() };
      const saved = JSON.parse(localStorage.getItem('erin_saved_screens') || '[]');
      saved.push(screen);
      localStorage.setItem('erin_saved_screens', JSON.stringify(saved));
      setSavedScreens(saved.map((s: { name: string }) => s.name));
    }
  };

  const loadSavedScreen = (name: string) => {
    const saved = JSON.parse(localStorage.getItem('erin_saved_screens') || '[]');
    const screen = saved.find((s: any) => s.name === name);
    if (screen) {
      setFilterGroups(screen.filterGroups);
      setShowSavedScreens(false);
    }
  };

  useEffect(() => {
    const saved = JSON.parse(localStorage.getItem('erin_saved_screens') || '[]');
    setSavedScreens(saved.map((s: { name: string }) => s.name));
  }, []);

  const formatNumber = (num: number) => {
    if (num >= 1e12) return (num / 1e12).toFixed(2) + 'T';
    if (num >= 1e9) return (num / 1e9).toFixed(2) + 'B';
    if (num >= 1e6) return (num / 1e6).toFixed(2) + 'M';
    if (num >= 1e3) return (num / 1e3).toFixed(2) + 'K';
    return num.toFixed(2);
  };

  return (
    <div className="h-full p-4">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-medium text-lg">Screener</h3>
          <p className="text-xs text-base-500">Filter instruments by fundamental and technical criteria</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={runScreen}
            disabled={loading}
            className="px-3 py-1.5 bg-primary-600 hover:bg-primary-700 text-white rounded text-sm disabled:opacity-50"
          >
            {loading ? 'Running...' : 'Run Screen'}
          </button>
          <button
            onClick={saveScreen}
            className="px-3 py-1.5 bg-base-800 hover:bg-base-700 text-white rounded text-sm"
          >
            Save Screen
          </button>
          <button
            onClick={() => setShowSavedScreens(!showSavedScreens)}
            className="px-3 py-1.5 bg-base-800 hover:bg-base-700 text-white rounded text-sm"
          >
            {showSavedScreens ? 'Hide' : 'Load'} Saved
          </button>
          <button
            onClick={addFilterGroup}
            className="px-3 py-1.5 bg-base-800 hover:bg-base-700 text-white rounded text-sm"
          >
            + Group
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4 p-2 bg-danger-600/20 border border-danger-600 rounded text-sm text-danger-400">
          {error}
        </div>
      )}

      {showSavedScreens && savedScreens.length > 0 && (
        <div className="mb-4 p-3 bg-base-800 rounded border border-base-700">
          <h4 className="font-medium mb-2">Saved Screens</h4>
          <div className="flex flex-wrap gap-2">
            {savedScreens.map(name => (
              <button
                key={name}
                onClick={() => loadSavedScreen(name)}
                className="px-2 py-1 bg-base-900 hover:bg-base-700 rounded text-xs text-base-300"
              >
                {name}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="mb-4 space-y-2">
        {filterGroups.map((group, groupIndex) => (
          <div key={group.id} className="bg-base-800 rounded-lg border border-base-700 p-4">
            <div className="flex items-center justify-between mb-3">
              <span className="font-medium">Group {groupIndex + 1} ({group.logic})</span>
              <div className="flex items-center gap-2">
                <select
                  value={group.logic}
                  onChange={(e) => setFilterGroups(prev => prev.map(g => g.id === group.id ? { ...g, logic: e.target.value as 'AND' | 'OR' } : g))}
                  className="px-2 py-1 bg-base-900 border border-base-700 rounded text-sm text-base-100"
                >
                  <option value="AND">AND</option>
                  <option value="OR">OR</option>
                </select>
                {filterGroups.length > 1 && (
                  <button
                    onClick={() => removeFilterGroup(group.id)}
                    className="p-1 hover:bg-base-700 rounded text-base-500 hover:text-red-400"
                    aria-label="Remove group"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
                  </button>
                )}
                <button
                  onClick={() => addFilter(group.id)}
                  className="px-3 py-1.5 bg-base-800 hover:bg-base-700 text-white rounded text-sm"
                >
                  + Filter
                </button>
              </div>
            </div>
            {group.filters.length === 0 ? (
              <p className="text-xs text-base-500">No filters in this group. Click '+ Filter' to add one.</p>
            ) : (
              <div className="space-y-2">
                {group.filters.map((filter) => (
                  <div key={filter.id} className="flex flex-wrap items-center gap-2 bg-base-900 rounded p-3">
                    <select
                      value={filter.field}
                      onChange={(e) => updateFilter(group.id, filter.id, { field: e.target.value, label: availableFields.find(f => f.key === e.target.value)?.label || '' })}
                      className="px-2 py-1 bg-base-800 border border-base-700 rounded text-sm text-base-100 w-40"
                    >
                      <option value="">Select field</option>
                      {availableFields.map(f => (
                        <option key={f.key} value={f.key}>{f.label}</option>
                      ))}
                    </select>
                    <select
                      value={filter.operator}
                      onChange={(e) => updateFilter(group.id, filter.id, { operator: e.target.value })}
                      className="px-2 py-1 bg-base-800 border border-base-700 rounded text-sm text-base-100 w-20"
                    >
                      {operators.map(op => (
                        <option key={op.value} value={op.value}>{op.label}</option>
                      ))}
                    </select>
                    <input
                      type="number"
                      value={filter.value as number}
                      onChange={(e) => updateFilter(group.id, filter.id, { value: parseFloat(e.target.value) })}
                      placeholder="Value"
                      className="px-2 py-1 bg-base-800 border border-base-700 rounded text-sm text-base-100 w-24"
                      step="any"
                    />
                    <span className="text-xs text-base-500">{filter.label}</span>
                    <button
                      onClick={() => removeFilter(group.id, filter.id)}
                      className="p-1 hover:bg-base-700 rounded text-base-500 hover:text-red-400"
                      aria-label="Remove filter"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {error && (
        <div className="mb-4 p-2 bg-danger-600/20 border border-danger-600 rounded text-sm text-danger-400">
          {error}
        </div>
      )}

      <div className="h-[calc(100%-400px)] min-h-[200px] overflow-auto">
        {loading ? (
          <div className="flex items-center justify-center h-64 text-base-500">
            <div className="animate-spin rounded-full h-8 w-8 border-2 border-primary-500 border-t-transparent mx-auto mb-2"></div>
            <p className="text-sm">Running screen...</p>
          </div>
        ) : results.length === 0 ? (
          <div className="text-center text-base-500 py-8">
            No results found. Adjust your filters and run the screen.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-base-700 text-left text-xs text-base-500 uppercase">
                  <th className="pb-2 pr-4">Symbol</th>
                  <th className="pb-2 pr-4">Name</th>
                  <th className="pb-2 pr-4 text-right">Price</th>
                  <th className="pb-2 pr-4 text-right">Mkt Cap</th>
                  <th className="pb-2 pr-4 text-right">P/E</th>
                  <th className="pb-2 pr-4 text-right">P/B</th>
                  <th className="pb-2 pr-4 text-right">Div Yield</th>
                  <th className="pb-2 pr-4 text-right">ROE</th>
                  <th className="pb-2 pr-4 text-right">Debt/Equity</th>
                  <th className="pb-2 pr-4 text-right">Current Ratio</th>
                  <th className="pb-2 pr-4 text-right">Net Margin</th>
                </tr>
              </thead>
              <tbody>
                {results.map((row, i) => (
                  <tr key={row.symbol} className={cn('border-b border-base-800/50', i % 2 === 0 && 'bg-base-800/50')}> 
                    <td className="py-2 pr-4 font-mono font-medium">{row.symbol}</td>
                    <td className="py-2 pr-4 truncate max-w-[150px]">{row.name}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.price > 0 ? `$${row.price.toFixed(2)}` : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.marketCap > 0 ? formatNumber(row.marketCap) : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.peRatio > 0 ? row.peRatio.toFixed(2) : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.pbRatio > 0 ? row.pbRatio.toFixed(2) : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.dividendYield > 0 ? row.dividendYield.toFixed(2) + '%' : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.roe > 0 ? row.roe.toFixed(2) + '%' : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.debtToEquity > 0 ? row.debtToEquity.toFixed(2) : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.currentRatio > 0 ? row.currentRatio.toFixed(2) : '—'}</td>
                    <td className="py-2 pr-4 text-right font-mono">{row.netMargin > 0 ? row.netMargin.toFixed(2) + '%' : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
