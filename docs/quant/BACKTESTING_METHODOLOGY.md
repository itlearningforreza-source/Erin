# Backtesting Methodology (actual)

**Status:** `market_intel.trading.backtest` + `ExecutionSimulator`; **`ExecutionSimulator` tested; full backtest NOT verified; NOT API-wired; no golden test.** `ENABLE_BACKTESTING` flag. Root `FINANCIAL_METHODOLOGY`/`docs` claims not all proven.

## What exists

- Event-ish backtest scaffolding; `ExecutionSimulator` (slippage/fees? `tests/unit/test_execution_simulator.py` 3 passed). `trading.tca`, `oms`, `paper_trading`. 

## Required but NOT verified / NOT implemented

- **Point-in-time data; no look-ahead proof.** (master; LIM-FM-007.)
- **Survivorship bias; delisted instruments.** **NOT.** (LIM-FM-007.)
- **Corporate actions in backtest.** **NOT.** (no adjusted data.)
- **Transaction fees, bid-ask spread, slippage, liquidity, position sizing, trading constraints, rebalancing schedules, market holidays.** Partial `ExecutionSimulator`; **not proven.** (LIM-FM-006.)
- **In-sample/out-of-sample, walk-forward, benchmark comparison, parameter sensitivity, robustness.** **NOT verified.**
- Metrics **CAGR, vol, Sharpe, Sortino, max-DD, Calmar, win-rate, turnover, exposure, profit factor.** scaffolding; **not golden-tested.**

## Deterministic + honest

No fabricated results; `ExecutionSimulator` real; **profitable backtest ≠ future profit.** No claim. 

## Recommended (Phase 5)

Golden backtest on synthetic series with known answer; inject corporate-action-correct data; prove no look-ahead; survivorship-safe universe; walk-forward; cost model; benchmark; sensitivity; output disclaimer.
