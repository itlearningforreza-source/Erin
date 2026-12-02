import { useRef, useEffect, useState } from 'react';
import type { PanelConfig } from '../contexts/LayoutContext';
import { useLayout } from '../contexts/LayoutContext';
import { cn } from '../utils/cn';

interface PanelProps {
  panel: PanelConfig;
  isActive: boolean;
}

export function Panel({ panel, isActive }: PanelProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isResizing, setIsResizing] = useState(false);

  const { updatePanel, movePanel, resizePanel, focusPanel } = useLayout();
  const dragStartRef = useRef({ x: 0, y: 0 });
  const resizeStartRef = useRef({ x: 0, y: 0, w: 0, h: 0 });

  const handleMouseDown = (e: React.MouseEvent) => {
    if ((e.target as HTMLElement).closest('.panel-header')) {
      setIsDragging(true);
      dragStartRef.current = { x: e.clientX, y: e.clientY };
      focusPanel(panel.id);
    }
  };

  const handleResizeMouseDown = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsResizing(true);
    resizeStartRef.current = {
      x: e.clientX,
      y: e.clientY,
      w: panel.position.w,
      h: panel.position.h,
    };
  };

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (isDragging) {
        const dx = e.clientX - dragStartRef.current.x;
        const dy = e.clientY - dragStartRef.current.y;
        movePanel(panel.id, {
          x: panel.position.x + dx,
          y: panel.position.y + dy,
        });
        dragStartRef.current = { x: e.clientX, y: e.clientY };
      } else if (isResizing) {
        const dx = e.clientX - resizeStartRef.current.x;
        const dy = e.clientY - resizeStartRef.current.y;
        resizePanel(panel.id, {
          w: Math.max(panel.minW || 4, resizeStartRef.current.w + dx),
          h: Math.max(panel.minH || 3, resizeStartRef.current.h + dy),
        });
      }
    };

    const handleMouseUp = () => {
      setIsDragging(false);
      setIsResizing(false);
    };

    if (isDragging || isResizing) {
      window.addEventListener('mousemove', handleMouseMove);
      window.addEventListener('mouseup', handleMouseUp);
    }
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging, isResizing, panel.id, panel.position.x, panel.position.y, panel.minW, panel.minH, movePanel, resizePanel]);

  const style: React.CSSProperties = {
    gridColumnStart: panel.position.x + 1,
    gridColumnEnd: `span ${panel.position.w}`,
    gridRowStart: panel.position.y + 1,
    gridRowEnd: `span ${panel.position.h}`,
    zIndex: panel.zIndex,
    opacity: panel.isVisible ? 1 : 0,
    pointerEvents: panel.isVisible ? 'auto' : 'none',
    transition: 'all 0.2s ease',
  };

  return (
    <div
      ref={panelRef}
      className={cn(
        'panel',
        isActive && 'panel-active',
        panel.isVisible ? 'panel-visible' : 'panel-hidden',
        'relative flex flex-col bg-base-900 border border-base-700 rounded-lg overflow-hidden'
      )}
      style={style}
      onMouseDown={handleMouseDown}
    >
      <div
        className="panel-header flex items-center justify-between px-2 py-1 bg-base-800 border-b border-base-700 cursor-move select-none"
      >
        <span className="text-xs font-medium text-base-300 truncate">{panel.title}</span>
        <div className="flex items-center gap-1">
          <button
            className="p-1 hover:bg-base-700 rounded transition-colors"
            onClick={(e) => { e.stopPropagation(); updatePanel(panel.id, { isVisible: false }); }}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>
      <div className="panel-content flex-1 overflow-hidden relative">
        {renderPanelContent(panel)}
        <div
          className="resize-handle se absolute bottom-0 right-0 w-4 h-4 cursor-se-resize"
          onMouseDown={handleResizeMouseDown}
        />
        <div
          className="resize-handle sw absolute bottom-0 left-0 w-4 h-4 cursor-sw-resize"
          onMouseDown={handleResizeMouseDown}
        />
        <div
          className="resize-handle ne absolute top-0 right-0 w-4 h-4 cursor-ne-resize"
          onMouseDown={handleResizeMouseDown}
        />
        <div
          className="resize-handle nw absolute top-0 left-0 w-4 h-4 cursor-nw-resize"
          onMouseDown={handleResizeMouseDown}
        />
      </div>
    </div>
  );
}

import { WatchlistPanel } from './WatchlistPanel';
import { ScreenerPanel } from './ScreenerPanel';
import { ChartPanel } from './ChartPanel';
import { useTheme } from '../contexts/ThemeContext';
import { DCFPanel } from './DCFPanel';
import { OptimizationPanel } from './OptimizationPanel';
import { RiskPanel } from './RiskPanel';
import { CryptoPanel } from './CryptoPanel';
import { AgentsPanel } from './AgentsPanel';
import { DataSourcesPanel } from './DataSourcesPanel';
import { QuantPanel } from './QuantPanel';

function renderPanelContent(panel: PanelConfig) {
  switch (panel.type) {
    case 'watchlist':
      return <WatchlistPanel />;
    case 'chart':
      return <ChartPanel />;
    case 'screener':
      return <ScreenerPanel />;
    case 'news':
      return <NewsPanel />;
    case 'notebook':
      return <NotebookPanel />;
    case 'settings':
      return <SettingsPanel />;
    case 'dcf':
      return <DCFPanel />;
    case 'optimize':
      return <OptimizationPanel />;
    case 'risk':
      return <RiskPanel />;
    case 'crypto':
      return <CryptoPanel />;
    case 'agents':
      return <AgentsPanel />;
    case 'datasources':
      return <DataSourcesPanel />;
    case 'quant':
      return <QuantPanel />;
    default:
      return <div className="p-4 text-center text-base-500">Panel: {panel.title}</div>;
  }
}

// Placeholder panel components (to be implemented)
function NewsPanel() {
  // No news source is connected in this build. We never show fabricated
  // headlines or attribute invented stories to real publishers.
  return (
    <div className="h-full p-4">
      <h3 className="font-medium mb-4">News Feed</h3>
      <div className="text-sm text-base-500">
        No news source connected. Connect a permitted news provider to see
        articles. No data is shown rather than fabricated.
      </div>
    </div>
  );
}

function NotebookPanel() {
  return (
    <div className="h-full p-4">
      <h3 className="font-medium mb-4">Research Notebook</h3>
      <div className="h-[calc(100%-3rem)] bg-base-950 rounded p-4 font-mono text-sm text-base-300">
        NOT_IMPLEMENTED. No Jupyter kernel is connected. Not a working notebook; no fabricated output.
      </div>
    </div>
  );
}

function SettingsPanel() {
  const { theme, setTheme } = useTheme(); // wired (was dead control)
  return (
    <div className="h-full p-4">
      <h3 className="font-medium mb-4">Settings</h3>
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2">Theme</label>
          <select className="w-full p-2 bg-base-800 border border-base-700 rounded" value={theme} onChange={(e) => setTheme(e.target.value === 'light' ? 'light' : 'dark')}>
            <option value="dark">Dark</option>
            <option value="light">Light</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-2">Data Provider</label>
          <div className="text-xs text-base-500">apps/api uses delayed <span className="font-mono">yfinance</span> fallback when the local store has no data. <span className="font-mono">source</span> + <span className="font-mono">is_realtime=false</span> shown; not real-time; not exchange-authoritative. No provider selection wired (no licensed feed).</div>
        </div>
      </div>
    </div>
  );
}
