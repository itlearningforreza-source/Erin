import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ChartPanel } from './ChartPanel';

vi.mock('../services/api', () => ({
  api: {
    searchInstruments: vi.fn().mockResolvedValue({ items: [] }),
    getQuoteHistoryByFigi: vi.fn().mockResolvedValue({ bars: [], source: 'unavailable', applied_adjustment: 'none', warnings: [] }),
  },
}));

describe('ChartPanel', () => {
  it('renders honest empty state and does not fabricate data', () => {
    render(<ChartPanel />);
    expect(screen.getByText(/Tidak ada data fabrikasi/i)).toBeTruthy();
    expect(screen.getByText(/bukan real-time/i)).toBeTruthy();
  });
});
