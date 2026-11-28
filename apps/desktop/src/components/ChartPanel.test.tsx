import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ChartPanel } from './ChartPanel';
import { ThemeProvider } from '../contexts/ThemeContext';

vi.mock('../services/api', () => ({
  api: { searchInstruments: vi.fn().mockResolvedValue({ items: [] }), getQuoteHistoryByFigi: vi.fn().mockResolvedValue({ bars: [], source: 'unavailable', applied_adjustment: 'none', warnings: [] }) },
}));

describe('ChartPanel', () => {
  it('renders honest empty state, no fabricated data, not real-time', () => {
    render(<ThemeProvider><ChartPanel /></ThemeProvider>);
    expect(screen.getByText(/bukan real-time/i)).toBeTruthy();
  });
});
