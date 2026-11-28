# Risk Methodology (actual)

**Status:** `market_intel.risk.var_engine.VaREngine` + `StressTestingEngine`; **IMPLEMENTED_UNVERIFIED here; NOT API-wired; `/risk/var/calculate` honest `501`.** No claim one model captures all risk. Assumptions + confidence surfaced in `VaRConfig`. Root `RISK` docs not fully proven.

## `VaREngine.calculate_var`

- **Historical** (empirical; `lookback_days=252`); **Parametric** delta-normal; **PARAMETRIC_EWMA** (`lambda_ewma=0.94`); **Monte Carlo** (`n_simulations`, distribution_engine); **CORNISH_FISHER**; **EXTREME_VALUE/EVT GPD** (`evt_threshold_pct=0.10`). `confidence_level`,`horizon_days`,`var_currency`. **Expected Shortfall** `es_value`. Component/marginal VaR. `to_dict` **`float`** (precision note). 
- **Backtest** `run_backtest`: exception rate, **Kupiec POF**, **Christoffersen independence**, **Basel traffic light**. Not tested here.
- **`StressTestingEngine`**: historical/hypothetical shocks; default scenarios; `run_stress_test`. Not tested/not API. `/risk/stress-tests` honest `501`.
- Known limits: stationarity; normal (parametric) vs fat tails; historical regime; GBM-ish MC assumptions; **no single VaR captures all** (LIM-FM-003/004/008). 

## Portfolio risk

Concentration/liquidity/beta/correlation/max-DD **scaffolding**; **not verified API.** `portfolio-risk` package empty. Portfolio ledger reconcile (library). 

## NOT implemented / honest

No live portfolio returns guaranteed; no licensed data; **`/risk/var/calculate` `501`.** No credit risk (LIM-FM-010). No claim. **Tests against synthetic + independent reference NOT yet here** (master §9) — Phase 4. 

## Assumptions & confidence

`VaRConfig` exposes; outputs include method+confidence+horizon. **No fabricated `var_value`.**
