import React from 'react';
import { TerminalLayout } from './layouts/TerminalLayout';
import { CommandBar } from './components/CommandBar';
import { ThemeProvider } from './contexts/ThemeContext';
import { ShortcutsProvider } from './contexts/ShortcutsContext';
import { LayoutProvider } from './contexts/LayoutContext';
import { useTheme } from './contexts/ThemeContext';
import { useShortcuts as useShortcutsHook } from './contexts/ShortcutsContext';

function AppContent() {
  const { theme } = useTheme();
  const { registerShortcut } = useShortcutsHook();

  // NOTE: `command+k`/`ctrl+k` are registered by <CommandBar/> (setIsOpen).
  // Do NOT register noop duplicates here; `registerShortcut` overwrites and
  // would silently kill the command bar. No noop shortcuts.
  React.useEffect(() => {}, [registerShortcut]);

  return (
    <div className={`erin-app ${theme}`} data-theme={theme}>
      <TerminalLayout />
      <CommandBar />
    </div>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <ShortcutsProvider>
        <LayoutProvider>
          <AppContent />
        </LayoutProvider>
      </ShortcutsProvider>
    </ThemeProvider>
  );
}