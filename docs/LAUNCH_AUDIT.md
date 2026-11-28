# ERIN Public Launch Readiness Audit

**Baseline:** after ERIN-4.0 Phase-1 (`main` `3ef9fafe`) + LEAN standard (`lean-standard` `8699d3a4`). **65→69 tests passing.** Re-derived from source + actual runs; prior docs not trusted. Companion `docs/audit/BASELINE_AUDIT.md`. **Status `PUBLIC_ALPHA`, not `PRODUCTION_READY`.**

## Baseline repository condition

Local-first **modular monolith**; FastAPI + Tauri/React + `erin.*`; SQLite+DuckDB; **no PG/Kafka/ClickHouse/real-time/licensed IDX**; **no LLM app-wired; no RAG; no corporate actions; no PG; migrations added (`schema_version`);** many `501`; empty scaffolding; **startup was broken, now fixed.** MIT license. `.env` gitignored. ~50 contradictory docs partly cleaned.

## Criticality ranking + defects

### P0 (startup/data-loss/security/materially-wrong output)
- **P0 App could not start** (`.portfolio`→`.portfolios`). **Fixed.**
- **P0 `~` DB path shadow empty DB.** **Fixed.**
- **P0 Fabricated market data** (bid/ask=last, USD, 0). **Fixed.**
- **P0 `adjustment` ignored / mixed.** **Fixed.**
- **P0 Fake `PENDING`.** **Fixed → 501.**
- **P0 `key_rate_duration` silent-zero.** **Fixed.**
- **P0 `SECRET_KEY` hardcoded historically.** **hardened.**
- **P0 `bond_pricing.__all__`.** **Fixed.**
No known remaining **P0** in verified paths. 

### P1 (essential workflow broken)
- `routers.__init__`/`get_duckdb_db`/DuckDB `INSTALL`/`CurrencyCode`/`metadata`/ruff. **Fixed.**
- Real DCF not exposed. **Fixed `POST /dcf`.**
- **Remaining P1:** **no versioned restore proof; `schema_version` not full; no rate-limit; no full security gate; frontend no tests; `ruff check .`/`mypy` not clean; CI `ci.yml` would fail; no clean-room fresh-install proof; real DB empty.** **Not all P1 fully resolved → not `PRODUCTION_READY`.** But primary local workflow works.

### P2/P3
`services/`,`middleware/`,`SELECT *`, nested tx, `LIKE`, `float` VaR, `protected_namespaces`, `datetime.utcnow`, empty packages, contradictory docs, `/health` trivial. 

## Feature status matrix

Status vocab. Paths actual. (Condensed; `docs/audit/BASELINE_AUDIT.md` deeper.)

| Feature | Status | Paths | Notes |
|---|---|---|---|
| App startup/health | WORKING_VERIFIED | `apps/api/.../main.py`,`core/database.py` | `/health` trivial not DB probe |
| `init_db` + `schema_version` migrations | WORKING_VERIFIED | `core/database.py`,`core/migrations.py`,`tests/unit/test_migrations.py` | no down-migration; no restore proof |
| AuthN/AuthZ | PARTIALLY_WORKING | `routers/auth.py` | `SECRET_KEY`,`type=access`,`is_active`,`ADMIN`,anti-IDOR; **no rate-limit/MFA-login/revocation** |
| `~` paths | WORKING_VERIFIED | `core/database.py` | expanduser+resolve |
| Secrets | WORKING_VERIFIED | `core/config.py`,`.gitignore`,`.env.example` | `.env` not committed; not scanned proven |
| Instruments search/profile | WORKING_VERIFIED | `routers/instruments.py`,`models` | ISO-4217; metadata; **seed empty** |
| **Market overview/summary/breadth/sector** | NOT_IMPLEMENTED | — | no market-overview endpoint |
| Quotes (delayed yfinance) | PARTIALLY_WORKING | `routers/market_data.py` | honest nulls; **not real-time; not authoritative; yfinance unofficial** |
| `/quotes/ws/quotes` | PLACEHOLDER | `routers/market_data.py` | no streaming; `streaming:false` |
| Price history `1d` | PARTIALLY_WORKING | `market_data.py`+DuckDB | `adjustment` honest; **no adjusted data; no corporate actions; `1d` only** |
| Provider attribution/freshness | PARTIALLY_WORKING | payloads; `docs/data/*` | `source`,`timestamp`,`is_realtime`,`applied_adjustment`,`warnings`; **not full; no license field; no stale flag** |
| **Provider registry/adapters** | WORKING_UNVERIFIED | `market_intel.adapters`,`data_core` | **apps/api uses yfinance directly; not all wired; no licensing runtime** |
| Company profile | PARTIALLY_WORKING | `routers/companies.py`,`market_intel.fundamental` | no seeded IDX; no normalization |
| **Financial statements** | PARTIALLY_WORKING | `fundamental.financial_statements_service` | no quarterly/YTD/TTM/restatement/Indonesian; not API-complete |
| **Financial ratios** | WORKING_UNVERIFIED | `fundamental.ratio_engine` | not API; not golden; no formula exposure to user; **not fully verified** |
| **Revenue growth/net income/margins/ROE/ROA/debt/P/E/P/B/EV-EBITDA/dividend** | PARTIALLY_WORKING | ratio engine + APIs | only if inputs available; **not all exposed; not verified; no incomplete-statement guard; no provenance in UI** |
| **DCF** | WORKING_VERIFIED | `market_intel.valuation.engine.DCFEngine`;`POST /api/v1/valuation/dcf`;`test_dcf_correctness` | FCFF; decimal-string; `422`; **not scenario; not full** |
| `POST /valuation/runs`,`/models*` | PLACEHOLDER | `routers/valuation.py` | honest `501`/`[]`; **no model store** |
| WACC/DDM/Comps/Precedent/SOTP/FCFE/RIM | WORKING_UNVERIFIED | `valuation.engine` | library; **not all wired/tested** |
| **BondPricer** | WORKING_VERIFIED (fixes) | `market_intel.fixed_income.analytics`,`bond_pricing` | `dv01`,`duration`,`convexity`,day-count; `key_rate_duration` raise; **no bootstrapping; analytics API `501`** |
| Fixed-income API | PARTIALLY_WORKING | `routers/fixed_income.py` | SQL; `501`; no seeded bonds; `YieldCurveBuilder` not wired |
| **Watchlist** | PARTIALLY_WORKING | `routers/watchlists.py`; frontend `WatchlistPanel` | SQL add/remove/list; **not full UI e2e; no frontend test** |
| Portfolio | PARTIALLY_WORKING | `routers/portfolios.py`;`market_intel.portfolio.domain` | SQL; anti-IDOR; **ledger not enforced at API; no risk; no reconciliation proof** |
| **Portfolio ledger** | WORKING_VERIFIED | `market_intel.portfolio.domain.Portfolio`;`test_portfolio_ledger` | BUY/SELL; **not API-enforced** |
| **Screener** | PARTIALLY_WORKING | `apps/desktop ScreenerPanel`; instruments filters | **only `asset_class`/`exchange`/`search`; no fundamentals screening; "only expose genuinely implemented"** |
| **VaR/Risk** | WORKING_UNVERIFIED | `market_intel.risk.var_engine`;`routers/risk.py` | `/var/calculate` **`501`**; model CRUD; **no live returns; not tested here** |
| **Stress test** | NOT_IMPLEMENTED (API) | `StressTestingEngine`;`/risk/stress-tests` `501` | library not wired |
| **Derivatives** | PARTIALLY_WORKING | `market_intel.derivatives`;`routers/derivatives.py` | `501` price/greeks; not verified; no real data |
| **Macro** | WORKING_UNVERIFIED | `market_intel.macro`;`macro_observations` | not app-wired; no provider; no revision |
| **News** | WORKING_UNVERIFIED | `market_intel.macro.news*`;`news-intel` empty | not app-wired; sentiment secondary; no verified provider |
| **AI research** | EXPERIMENTAL / NOT_IMPLEMENTED (API) | `erin.ai_intelligence`;`market_intel.ai`;`routers/ai.py` `501` | no LLM; no RAG; no citation; **not exposed; honest**; `test_agents`. **Not public AI feature.** |
| **Corporate actions** | NOT_IMPLEMENTED | `adjusted_quotes`; docs | no splits/dividends/rights; `factor=1`; LIM-DATA-004 |
| **Real-time** | NOT_IMPLEMENTED | `is_realtime:false`; `ENABLE_REALTIME_QUOTES` | no feed |
| **Indonesia intelligence** | NOT_IMPLEMENTED (data) | generic; `IDR` open | no IDX/OJK/BI/BPS; no banking; no Indonesian accounting |
| **Screener/AI/report/export** | PARTIALLY/NOT | `apps/desktop`,`/ai` `501` | no verified export; no report |
| **Desktop UI** | PARTIALLY_WORKING | `apps/desktop` | `pnpm typecheck`; **`pages/` empty; no tests; honest `501`; not marketing-ready** |
| **Rust** | WORKING_UNVERIFIED | `apps/desktop/src-tauri` | shell only |
| **CI** | PARTIALLY_WORKING | `.github/workflows/ci.yml`,`ci-cd.yaml` | exists; **`ruff check .`/`mypy .`/format/biome would FAIL; not proven green**; secrets scan not proven |
| **Docs** | PARTIALLY_WORKING | `README`,`docs/**` | improved; some root contradiction remains |

## Prioritized repair plan

1. **DONE P0/P1:** startup, `~`, no-fab, honest `501`, `adjustment`, bond, currency/metadata, `SECRET_KEY`, real `POST /dcf`, `schema_version`. 
2. **Remaining P1 (block production, not alpha):** clean-room fresh-install proof; **backup+restore test; migration restore test; no auto-destructive; `schema_version`+down policy; rate-limit; full security scan gate; `ruff`/`mypy` clean; CI green; frontend tests.** 
3. **P2/P3:** services/middleware; `SELECT *`; nested tx; `LIKE`; `float→Decimal`; `protected_namespaces`; empty packages cleanup; docs de-dupe. 
4. **Feature (not P0/P1):** corporate actions; reconciliation; provenance; screener-on-fundamentals; wire `BondPricer`/`VaR`/ratio; **licensed IDX; PG-if-measured; RAG; autonomous.** 

## Launch readiness conclusion

**Primary local workflow works; honest; tested; docs.** **No known P0; P1 hardening not complete.** **`PUBLIC_ALPHA`, not `PUBLIC_BETA/RELEASE_CANDIDATE/PRODUCTION_READY`.** 
