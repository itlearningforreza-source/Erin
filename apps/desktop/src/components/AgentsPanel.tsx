import { useEffect, useState } from 'react';
import { api } from '../services/api';

export function AgentsPanel() {
  const [agents, setAgents] = useState<any[]>([]);
  const [providers, setProviders] = useState<any>({ providers: [], configured: [] });
  const [agentId, setAgentId] = useState('warren-buffett');
  const [provider, setProvider] = useState('openai');
  const [symbol, setSymbol] = useState('');
  const [query, setQuery] = useState('Analyze the investment merits. Flag missing data; do not invent numbers.');
  const [context, setContext] = useState('');
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.listAgents().then((a) => setAgents(a || [])).catch(() => setAgents([]));
    api.listLLMProviders().then(setProviders).catch(() => {});
  }, []);

  async function run() {
    setLoading(true); setError(null); setResult(null);
    try {
      const out = await api.analyzeWithAgent(agentId, { query, symbol: symbol || undefined, context: context || undefined, provider });
      setResult(out);
    } catch (e: any) {
      setError(e?.response?.data?.detail ? String(e.response.data.detail) : e?.message || 'agent error');
    } finally { setLoading(false); }
  }

  return (
    <div className="h-full overflow-auto p-3 text-sm">
      <h3 className="font-medium mb-1">AI Investor Agents</h3>
      <p className="text-xs text-base-500 mb-3">LLM-generated research emulating public investing styles; not affiliated; not investment advice; no data invented. Requires your LLM provider key (OpenAI / Gemini / Groq).</p>
      <div className="text-xs text-base-400 mb-2">Providers: {providers.providers?.map((p: any) => `${p.provider_id}${p.configured ? ' ✓' : ' (no key)'}`).join(', ') || '—'}</div>
      <div className="grid grid-cols-2 gap-2 mb-2">
        <label><span className="text-xs text-base-400">Agent</span><select className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={agentId} onChange={(e) => setAgentId(e.target.value)}>
          {agents.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
        <label><span className="text-xs text-base-400">LLM provider</span><select className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={provider} onChange={(e) => setProvider(e.target.value)}>
          <option value="openai">openai</option><option value="gemini">gemini</option><option value="groq">groq</option></select></label>
      </div>
      <label className="block mb-2"><span className="text-xs text-base-400">Symbol (optional)</span><input className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" value={symbol} onChange={(e) => setSymbol(e.target.value)} /></label>
      <label className="block mb-2"><span className="text-xs text-base-400">Query</span><textarea className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" rows={2} value={query} onChange={(e) => setQuery(e.target.value)} /></label>
      <label className="block mb-2"><span className="text-xs text-base-400">Context (only facts the agent may use)</span><textarea className="w-full mt-0.5 p-1.5 bg-base-800 border border-base-700 rounded" rows={3} value={context} onChange={(e) => setContext(e.target.value)} /></label>
      <button className="px-3 py-1.5 bg-primary-600 rounded" onClick={run} disabled={loading}>{loading ? 'Analyzing…' : 'Run agent'}</button>
      {error && <div className="mt-3 text-red-400 text-xs">{error}</div>}
      {result && <div className="mt-3 border border-base-800 rounded p-2 text-xs">
        <div className="text-base-400 mb-1">{result.agent_name} · {result.provider}/{result.model}</div>
        <div className="whitespace-pre-wrap">{result.analysis}</div>
        <div className="text-base-500 mt-2">{result.disclaimer}</div>
      </div>}
    </div>
  );
}
