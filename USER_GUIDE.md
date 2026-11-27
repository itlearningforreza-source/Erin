# USER_GUIDE.md

**Honest. Pre-alpha. No production-readiness; no real-time; no Indonesia-first verified data; no fabricated data; no order placement.** Every *claimed* visible action that works is listed; others are placeholders/`501`. 

## What works now (evidence)
- **Backend** `erin.api.main:app` on `:8000`, `/api/docs`, `/api/v1/...`, `/health`. 
- **Served API (single `/api/v1/...` after fix):** `auth` register/login/refresh/logout/me/change-password + MFA *setup/verify* (**note: MFA NOT enforced on login; not a security guarantee**); `quotes` real-time-ish `yfinance` + `quotes/{figi}/history` + `/ws/quotes` (**not real streaming; `source=unavailable`; `currency=USD`; no real-time honest label**); `instruments`,`companies` (+financials/ratios/peers — **often empty; not verified; `source`...); `watchlists` (auth; **note double-prefix fixed**); `portfolios` (**note `remove_position` IDOR + no cash/position sync; not reliable**); `valuation` (**`PENDING`/`501`/`[]` — not working**); `risk` (**`PENDING`/`501`/not scoped**); `fixed-income` (**`501`**); `derivatives` (**`501`**); `workspace` (**`501` notebooks**); `ai` (**`501`/no-op**); `admin` (**note RBAC substring; double-prefix fixed; `data_health` real**); `data_health`. 
- **Frontend** `apps/desktop`: terminal layout, `CommandBar`, themes, `WatchlistPanel`, `ScreenerPanel`, `Panel` (watchlist/screener; **`chart` no ChartPanel→default; `news` honest empty; `notebook`/`settings` placeholder; unwired controls; `layouts/shortcuts`; `lightweight-charts` not fed; no tests**). `tsc`+`vite build`. **No proprietary Bloomberg branding.** 
- **Real engine library** `erin.market_intel.*` (not all exposed). 
- **No order placement. `orders` honest 501. No paper trading served. `ENABLE_PAPER_TRADING=false`. No AI autonomous trades.** 

## Data honesty
No fabricated data; no `MOCK` in served app; `source=unavailable` when no data; **no claim real-time; `yfinance` unofficial scraping; no Indonesian verified data; no corporate-action applied; no AS-OF; no provenance complete; no unit scaling; `Decimal/float`.** `docs/`. 

## Limitations
See `KNOWN_LIMITATIONS.md`, `IMPLEMENTATION_STATUS.md`, `COMPLETE_AUDIT.md`, `SECURITY_ASSESSMENT.md`, `FINANCIAL_MODEL_VALIDATION.md`. 

## How to run (dev)
See `DEPLOYMENT_GUIDE.md`. `pytest tests`→36 passed. `tsc`/`vite build`. **Not production.** 

## Not provided
production guarantees; Indonesia-first full; licensed data; real-time; working valuation/risk/fixed-income/derivatives endpoints; AI-grounded (non-fabricating) reports; compliance; "every action works." 
