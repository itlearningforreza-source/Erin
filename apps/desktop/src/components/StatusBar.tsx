import { useState, useEffect } from 'react';
import { useTheme } from '../contexts/ThemeContext';

export function StatusBar() {
  const { theme } = useTheme();
  const [time, setTime] = useState(new Date());
  const [connected, setConnected] = useState<boolean | null>(null);

  useEffect(() => {
    let cancelled = false;
    const check = async () => {
      try {
        const r = await fetch('/health', { method: 'GET' });
        const ok = r.ok && ((await r.json().catch(() => ({}))).status === 'healthy');
        if (!cancelled) setConnected(ok);
      } catch { if (!cancelled) setConnected(false); }
    };
    check();
    const iv = setInterval(check, 15000);
    return () => { cancelled = true; clearInterval(iv); };
  }, []);

  useEffect(() => {
    const interval = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <footer className="terminal-statusbar h-7 px-4 flex items-center justify-between bg-base-900 border-t border-base-800 select-none text-xs">
      <div className="flex items-center gap-4">
        <span className="text-base-500">Ready</span>
        <span className="text-base-500">|</span>
        <span className="text-base-500 font-mono">ERIN v0.1.0-dev</span>
        <span className="text-base-500">|</span>
        <span className="text-base-500 font-mono">Mode: {theme}</span>
      </div>
      <div className="flex items-center gap-4">
        <span className="text-base-500 font-mono">
          {time.toLocaleTimeString()}
        </span>
        <span className="text-base-500">|</span>
        <span className={`flex items-center gap-1 ${connected === true ? 'text-green-400' : connected === false ? 'text-red-400' : 'text-base-500'}`}>
          <span className={`w-2 h-2 rounded-full ${connected === true ? 'bg-green-400' : connected === false ? 'bg-red-400' : 'bg-base-500'}`} />
          <span>{connected === true ? 'API reachable' : connected === false ? 'API unreachable' : 'checking…'}</span>
        </span>
      </div>
    </footer>
  );
}