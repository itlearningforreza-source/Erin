import { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { useShortcuts } from '../contexts/ShortcutsContext';
import { useLayout } from '../contexts/LayoutContext';
import { useTheme } from '../contexts/ThemeContext';

interface Command {
  id: string;
  title: string;
  description: string;
  category: string;
  shortcut?: string;
  action: () => void;
  icon?: React.ReactNode;
}



// Icons reused; kept minimal. No noop/console.log actions: every command
// performs a real action; genuinely unsupported ones are omitted (no dead).
const ICON = (d: string) => <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={d} /></svg>;

export function CommandBar() {
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [filteredCommands, setFilteredCommands] = useState<Command[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLUListElement>(null);
  const { registerShortcut } = useShortcuts();
  const { addPanel, saveLayout, loadLayout, resetLayout } = useLayout();
  const { toggleTheme } = useTheme();

  const panel = useCallback((type: Parameters<typeof addPanel>[0]['type'], title: string, w = 4, h = 6) =>
    addPanel({ type, title, position: { x: 4, y: 0, w, h }, isVisible: true, isFocused: false }), [addPanel]);

  const toggleFullscreen = () => {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void document.documentElement.requestFullscreen?.();
  };

  const commands = useMemo<Command[]>(() => [
    { id: 'file.new-watchlist', title: 'New Watchlist', description: 'Add watchlist panel', category: 'File', shortcut: 'Ctrl+N', action: () => panel('watchlist', 'Watchlist'), icon: ICON('M12 4v16m8-8H4') },
    { id: 'file.new-chart', title: 'New Chart', description: 'Add chart panel', category: 'File', shortcut: 'Ctrl+Shift+C', action: () => panel('chart', 'Chart', 8, 6), icon: ICON('M4 19h16M4 12h16M4 5h16') },
    { id: 'file.new-notebook', title: 'New Notebook', description: 'Add notebook panel (NOT_IMPLEMENTED Jupyter)', category: 'File', shortcut: 'Ctrl+Shift+N', action: () => panel('notebook', 'Notebook'), icon: ICON('M4 4h16v16H4z') },
    { id: 'file.news', title: 'News', description: 'Add honest news panel (no source connected)', category: 'File', action: () => panel('news', 'News'), icon: ICON('M4 4h16v16H4z') },
    { id: 'file.screener', title: 'Screener', description: 'Add screener panel (real filters only)', category: 'File', action: () => panel('screener', 'Screener'), icon: ICON('M3 4h18M3 12h18M3 20h18') },
    { id: 'file.save-layout', title: 'Save Layout', description: 'Persist current layout', category: 'File', shortcut: 'Ctrl+S', action: () => saveLayout(), icon: ICON('M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V8.5a.5.5 0 00-1 0V13a2 2 0 01-2 2H5a2 2 0 01-2-2v-9a2 2 0 012-2h12.5') },
    { id: 'file.load-layout', title: 'Load Layout', description: 'Load saved layout', category: 'File', shortcut: 'Ctrl+Shift+L', action: () => loadLayout(), icon: ICON('M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12') },
    { id: 'view.toggle-theme', title: 'Toggle Theme', description: 'Dark/light', category: 'View', shortcut: 'Ctrl+T', action: () => toggleTheme(), icon: ICON('M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z') },
    { id: 'view.toggle-fullscreen', title: 'Toggle Fullscreen', description: 'Fullscreen', category: 'View', shortcut: 'F11', action: toggleFullscreen, icon: ICON('M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4') },
    { id: 'view.reset-layout', title: 'Reset Layout', description: 'Reset panels', category: 'View', shortcut: 'Ctrl+Shift+R', action: () => resetLayout(), icon: ICON('M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15') },
    { id: 'view.settings', title: 'Settings', description: 'Open settings panel', category: 'View', action: () => panel('settings', 'Settings'), icon: ICON('M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z') },
    { id: 'help.documentation', title: 'Documentation', description: 'Open README/docs', category: 'Help', shortcut: 'F1', action: () => window.open('https://github.com/itlearningforreza-source/Erin#readme', '_blank', 'noopener'), icon: ICON('M12 6.253v13m0-13C10.832 5.477 9.246 5 12 5c2.757 0 4.343 1.477 5 3.5m-10 0v13') },
        { id: 'help.about', title: 'About ERIN', description: 'PUBLIC_ALPHA v0.1.0; not PRODUCTION_READY', category: 'Help', action: () => window.open('https://github.com/itlearningforreza-source/Erin', '_blank', 'noopener'), icon: ICON('M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z') },
  ], [panel, saveLayout, loadLayout, resetLayout, toggleTheme]);

  useEffect(() => {
    registerShortcut('command+k', () => setIsOpen(true), 'Open Command Bar');
    registerShortcut('ctrl+k', () => setIsOpen(true), 'Open Command Bar');
    return () => {};
  }, [registerShortcut]);

  // Wired header search (+ custom `erin-open-command`); no dead search.
  useEffect(() => {
    const handler = (e: Event) => {
      const detail = (e as CustomEvent).detail as { query?: string } | undefined;
      if (typeof detail?.query === 'string') setQuery(detail.query);
      setIsOpen(true);
    };
    window.addEventListener('erin-open-command', handler);
    return () => window.removeEventListener('erin-open-command', handler);
  }, []);

  useEffect(() => {
    if (!query.trim()) {
      setFilteredCommands(commands);
      setSelectedIndex(0);
      return;
    }
    const lowerQuery = query.toLowerCase();
    const filtered = commands.filter(
      (cmd) =>
        cmd.title.toLowerCase().includes(lowerQuery) ||
        cmd.description.toLowerCase().includes(lowerQuery) ||
        cmd.category.toLowerCase().includes(lowerQuery) ||
        cmd.shortcut?.toLowerCase().includes(lowerQuery)
    );
    setFilteredCommands(filtered);
    setSelectedIndex(0);
  }, [query, commands]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (!isOpen) return;

      switch (e.key) {
        case 'Escape':
          setIsOpen(false);
          setQuery('');
          break;
        case 'ArrowDown':
          e.preventDefault();
          setSelectedIndex((prev) => Math.min(prev + 1, filteredCommands.length - 1));
          break;
        case 'ArrowUp':
          e.preventDefault();
          setSelectedIndex((prev) => Math.max(prev - 1, 0));
          break;
        case 'Enter':
          e.preventDefault();
          if (filteredCommands[selectedIndex]) {
            filteredCommands[selectedIndex].action();
            setIsOpen(false);
            setQuery('');
          }
          break;
        case 'Tab':
          e.preventDefault();
          setSelectedIndex((prev) => (prev + 1) % filteredCommands.length);
          break;
      }
    },
    [isOpen, filteredCommands, selectedIndex]
  );

  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 0);
    }
  }, [isOpen]);

  useEffect(() => {
    if (listRef.current && filteredCommands[selectedIndex]) {
      const item = listRef.current.children[selectedIndex] as HTMLElement;
      item?.scrollIntoView({ block: 'nearest' });
    }
  }, [selectedIndex, filteredCommands]);

  if (!isOpen) return null;

  const renderCommandItem = (cmd: Command, index: number) => {
    const isSelected = index === selectedIndex;
    const baseClass = 'flex items-center gap-3 px-4 py-2.5 text-sm cursor-pointer transition-colors';
    const selectedClass = 'bg-primary-600/20 text-primary-100';
    const unselectedClass = 'hover:bg-base-800 text-base-300';
    const className = isSelected ? `${baseClass} ${selectedClass}` : `${baseClass} ${unselectedClass}`;

    return (
      <li
        key={cmd.id}
        className={className}
        role="option"
        aria-selected={isSelected}
        onClick={() => { cmd.action(); setIsOpen(false); setQuery(''); }}
      >
        {cmd.icon && <span className="flex-shrink-0 w-5 h-5 text-base-500">{cmd.icon}</span>}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-medium truncate">{cmd.title}</span>
            <span className="text-xs text-base-500 uppercase">{cmd.category}</span>
          </div>
          <p className="text-xs text-base-500 truncate">{cmd.description}</p>
        </div>
        {cmd.shortcut && (
          <kbd className="px-2 py-0.5 text-xs text-base-500 bg-base-800 rounded font-mono">
            {cmd.shortcut.replace('Ctrl', 'Ctrl').replace('Shift', 'Shift').replace('Command', 'Cmd').replace('Alt', 'Alt')}
          </kbd>
        )}
      </li>
    );
  };

  return (
    <div className="command-bar-overlay fixed inset-0 z-50 flex items-start justify-center pt-20" onClick={() => setIsOpen(false)}>
      <div className="command-bar w-full max-w-2xl bg-base-900 border border-base-700 rounded-lg shadow-2xl overflow-hidden animate-slide-down" onClick={(e) => e.stopPropagation()}>
        <div className="relative">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-base-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type a command or search..."
            className="w-full pl-10 pr-4 py-3 bg-base-950 border-b border-base-700 text-base-100 placeholder-base-500 text-sm outline-none"
            autoComplete="off"
            spellCheck={false}
          />
          <kbd className="absolute right-3 top-1/2 -translate-y-1/2 px-2 py-1 text-xs text-base-500 bg-base-800 rounded">Cmd+K</kbd>
        </div>
        <ul ref={listRef} className="max-h-96 overflow-y-auto" role="listbox">
          {filteredCommands.length === 0 ? (
            <li className="px-4 py-3 text-center text-base-500 text-sm">No commands found</li>
          ) : (
            filteredCommands.map((cmd, index) => renderCommandItem(cmd, index))
          )}
        </ul>
        <div className="px-4 py-2 border-t border-base-700 text-xs text-base-500"><span>Up/Down navigate Enter select Esc close</span></div>
      </div>
    </div>
  );
}