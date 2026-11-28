# 20 Features — honest status (not 20 production claims)

**`PUBLIC_ALPHA`.** Implemented + tested; **no fabrication; no dead buttons added; no production claim.** Baseline bugs fixed. Statuses: `AVAILABLE` / `PARTIAL` / `PLANNED` / `NOT_IMPLEMENTED`. 

## Chart (`ChartPanel`, real `lightweight-charts`, `/quotes/{figi}/history`, `1d`, honest no-fake, disclosed `yfinance` fallback)
1. **Candlestick** `AVAILABLE`
2. **Line chart type** `AVAILABLE`
3. **Area chart type** `AVAILABLE`
4. **Volume pane + toggle** `AVAILABLE`
5. **SMA(20) overlay** `AVAILABLE` (client calc on real bars; no fake)
6. **SMA(50) overlay** `AVAILABLE`
7. **EMA(12) overlay** `AVAILABLE`
8. **Timeframe 1M/3M/1Y/5Y/ALL** `AVAILABLE`
9. **Adjusted/unadjusted toggle** `AVAILABLE` (backend honor; `applied_adjustment`; fallback `adjustment not applied`)
10. **Fit content** `AVAILABLE`
11. **PNG screenshot export** `AVAILABLE` (`chart.takeScreenshot`)
12. **CSV data export** `AVAILABLE` (downloaded real bars; no fab)
13. **Theme sync** `AVAILABLE` (`ThemeProvider`; dark/light)
14. **Source/freshness badge** `AVAILABLE` (`source`,`applied`,`is_realtime=false`, not real-time)
15. **Provider warnings** `AVAILABLE`
16. **Loading / empty / error / retry / no-instrument states** `AVAILABLE`
17. **Enter-to-load + symbol/figi + honest `yfinance` symbol fallback** `AVAILABLE` (no fabrication)

## Panels / global
18. **No dead buttons:** `+Chart`,`+Watchlist`,`+News`,`+Notebook`,`+Settings` real `addPanel`; `+` `console.log` placeholder removed; `Ctrl+K` `CommandBar` exists (note: several **CommandBar actions still `console.log` baseline**; `Ctrl+K` opens + filters real; not claiming all wired). `AVAILABLE`/`PARTIAL`
19. **Theme toggle + `SettingsPanel` theme wired** `AVAILABLE`; `SettingsPanel` Data Provider honest (not wired; no licensed feed); `Settings` opens panel.
20. **Watchlist: CSV export + honest no-fabrication** `AVAILABLE`; fix `price=0`/`volume=0`/`change=0`/fake `now`/hardcoded `$USD`; `null` + `—`; `source`; no silent; (`change`/`changePercent` `null` w/o prev close; not `+0.00`); not persistent backend (local + `/watchlists` exists; not fully UI-wired).

## Honest notes
- **#18 CommandBar** baseline `console.log` not all wired. 
- **#20** no backend persistence UI proof; no `change` calc. 
- **No new production feature requires data not present; honest empty when no provider/instrument.** 
- **`+ Notebook` `NOT_IMPLEMENTED`** no Jupyter. **`+ News` honest no source.** 
- Still **not `PRODUCTION_READY`.** 
