# ERIN Baseline Forensic Audit (Phase Zero / Phase 1)

**Repository:** `https://github.com/itlearningforreza-source/Erin`
**Local working copy:** `/home/rezaahmadkhairuddin/ERIN`
**Branch:** `main`, working tree clean before changes.
**Baseline commit:** `ceaca8cc fix: remediate ERIN per audit — honest outputs, security, correctness`
**Backup before changes:** `/home/rezaahmadkhairuddin/.erin-backup-20261127-153610` (full `cp -a` of repo incl. `.git`, `.venv`, `~` shadow dir; venv also restorable via `uv sync` + `uv pip install -e ...`). No user data was deleted; no migrations run.
**Audit date:** 2026-11-27
**Auditor stance:** Existing docs (`README`, `ARCHITECTURE`, `KNOWN_LIMITATIONS`, `COMPLETE_AUDIT`, `ERIN_FORENSIC_AUDIT`, `TECHNICAL_FINDINGS`, `FEATURE_REGISTRY`, …) were **not** trusted; everything below was re-derived from source, config, and test execution.

---

## 1. Actual architecture (what is genuinely implemented)

ERIN is a **local-first, single-process modular monolith** in a **mixed-language monorepo**. It is **not** the distributed system many root docs claim.

### Repository map (top level)

```
ERIN/
├── apps/
│   ├── api/            # FastAPI app "erin-api" (Python 3.12). THE runtime backend.
│   │   └── src/erin/api/{main.py, core/{config,database}, routers/, models/, middleware/(empty), services/(empty)}
│   └── desktop/        # Tauri 2 + React 18 + Vite + TypeScript frontend "@erin/desktop"
│       ├── src/{App,main,components,layouts,contexts,hooks,services,stores,pages(empty!),assets}
│       └── src-tauri/  # Rust Tauri shell (Cargo workspace member)
├── packages/           # uv workspace members; namespace package `erin`
│   ├── market-intel/   # erin.market_intel  ← ONLY substantive domain package
│   ├── data-core/      # erin.data_core     (connectors, source registry, integrity, document pipeline, discovery)
│   ├── data-infra/     # erin.data_infra    (ingestion, quality, storage: sqlite/duckdb/parquet/lancedb)
│   ├── ai-intelligence/# erin.ai_intelligence (agent framework; tested)
│   ├── market-intel core/ erin.core (config/exceptions/logging inside market-intel)
│   └── (empty scaffolding — src/ has NO .py): ai-core, derivatives, equity-research,
│       fixed-income, governance, macro-intel, news-intel, portfolio-risk, quant-core,
│       quant-finance, shared-types, ui-core, workspace
├── backends/           # backends.json — references EXTERNAL `openbb-api`/`openbb-mcp` processes, not this code
├── infrastructure/     # k8s/helm/argocd/terraform — NOT wired to anything runnable; no cluster
├── tests/              # pytest: unit/(+my new tests), integration(empty), property(empty), contracts(empty), e2e(empty); conftest adds all src roots
├── docs/, docs/adr, docs/design, docs/runbooks
├── Cargo.toml/lock     # Rust workspace (Tauri app only)
├── package.json        # pnpm workspaces: apps/desktop, packages/ui-core
├── pyproject.toml      # uv workspace + pinned deps
├── docker-compose.yml, Dockerfile-less; infrastructure/*
└── ~50 root-level *.md docs (largely aspirational / contradictory; see §4)
```

### Technology stack (verified)

- **Backend:** Python 3.12, FastAPI 0.111, uvicorn, pydantic v2, SQLAlchemy 2 (dep) + **raw `sqlite3`** actually used, **DuckDB 1.0**, alembic (dep; no migrations dir wired), pytest 8 + pytest-asyncio + hypothesis, ruff 0.4.3 (config was invalid; fixed).
- **DB/storage:** **SQLite** (`~/.erin/data/erin.db`, WAL, FK on) for transactional/metadata; **DuckDB** (`~/.erin/data/erin_analytics.duckdb`) for analytics; `raw_quotes`/`normalized_quotes`/`adjusted_quotes`; Parquet dir (empty); LanceDB (dep; only `data-infra` storage shim, unused by app). **No PostgreSQL, no Redis-in-use, no Kafka, no ClickHouse** despite claims. `REDIS_URL` default set but no client constructed. `docker-compose.yml` — see §4.
- **Frontend:** React 18 + Tauri 2 + Vite + TS + Radix + TanStack Query + lightweight-charts + zustand/jotai; **vitest configured but ZERO test files**; `pages/` empty; `apps/ui-core` minimal.
- **AI:** `erin.ai_intelligence` agent skeletons (discovery/acquisition/extraction/verification/knowledge/monitoring/research/orchestrator) — deterministic shells; `erin.market_intel.ai.*` (assistant/rag/tools) **not wired into `apps/api`**; LLM keys read from env but **no LLM call is made in the shipped API**; `/api/v1/ai/*` are `501`/no-op. `market_intel.ai.tools` has a SELECT-only SQL guard + SSRF guard but **is not exposed via `apps/api`**.
- **Data providers:** `erin.market_intel.adapters` — `yfinance`, `openbb`, `fred`, `alpha_vantage`, `sec_edgar`, base + registry; **`apps/api` bypasses these adapters and calls `yfinance` directly**; only **`yfinance`** (unofficial, delayed, no SLA) + **FRED** (needs key) + **OpenBB** (external process, `backends.json` points at `openbb-api :6900`, not started by this app) are usable. **No licensed IDX/BEI/OJK/BI/BPS feed. No real-time.** Synthetic/fabricated data must not appear; verified none in shipped paths after fixes.
- **Rust:** Tauri 2 shell only; no ERIN domain logic in Rust.

### Entry points & execution paths

- Backend entry: `apps/api/src/erin/api/main.py:app` (FastAPI `lifespan` → `init_db()`). **Was broken; fixed.**
- 94 HTTP routes after fix. Prefix `/api/v1`. Auth `OAuth2` bearer; `/health`. OpenAPI `/api/docs`.
- `init_db()` creates ~30 SQLite tables (`users`, `roles`, `instruments`, `quotes`, `adjusted_quotes`(sqlite mirror), `bonds`, `yield_curves`, `portfolios`, `positions`, `transactions`, `var_models`, `var_results`, `tool_definitions`, `tool_calls`, `workspace_*`, …). **No versioned migrations; `CREATE TABLE IF NOT EXISTS` only; no schema versioning/rollback.**
- Frontend entry `apps/desktop/src/main.tsx`, `App.tsx`, calls `apps/desktop/src/services/api.ts` → `/api/v1/...`. `VITE_API_BASE_URL`. Tauri backend `src-tauri`.
- Workers: `erin.data_infra.ingestion.scheduler`, `scripts/start_ingestion.py`, `scripts/seed_database.py`, `scripts/initialize_providers.py`. **Not started by app; not verified against live providers.**

---

## 2. Feature implementation matrix

Status vocabulary per master prompt. "Verified" = passed meaningful tests **here**. Absence of a row does not mean absence of code.

### Core platform

| Feature | Status | Real implementation | Notes / defects |
|---|---|---|---|
| FastAPI app startup | **IMPLEMENTED_VERIFIED** (after fix) | `apps/api/src/erin/api/main.py` | **Was BROKEN**: `routers/__init__.py` did `from .portfolio import router` but file is `portfolios.py` → `ModuleNotFoundError`, app could not start. **Fixed.** Added regression test. |
| Health check | IMPLEMENTED_VERIFIED | `GET /health` | static `{"status":"healthy"}`; does **not** check DB/provider; honestly trivial. |
| `init_db` | IMPLEMENTED_UNVERIFIED | `core/database.py` | `CREATE TABLE IF NOT EXISTS`; **no migrations**; sqlite `isolation_level=None` + manual `commit()` (no-op) — relies on autocommit; transaction ctx `sqlite_transaction` opens NEW conn + `commit()` on autocommit conn (ineffective); concurrency on shared `check_same_thread=False` conn. |
| `get_sqlite_db` / `get_duckdb_db` | IMPLEMENTED_VERIFIED (after fix) | `core/database.py` | `get_duckdb_db` `finally: conn.close()`. |
| **`~` path expansion** | **IMPLEMENTED_VERIFIED** (after fix) | `core/database.py` | **Was BROKEN**: `Path(settings.SQLITE_PATH)` with `.env SQLITE_PATH=~/.erin/...` created a **literal `~/` dir in CWD** and shadowed the real DB with an empty one. `os.path.expanduser(...).resolve()`. `.env` defaults also rely on `~`. **Fixed + tests.** Same for DuckDB. (Pre-existing stray `ERIN/~/` left untouched; backed up.) |
| DuckDB offline startup | **IMPLEMENTED_VERIFIED** (after fix) | `get_duckdb_connection` | **Was BROKEN**: `INSTALL parquet; LOAD parquet` requires network. `INSTALL` failure aborted connections. Wrapped; `LOAD` first. |
| CORS | IMPLEMENTED_UNVERIFIED | `main.py` | `allow_origins=settings.CORS_ORIGINS` (localhost tauri). `allow_credentials=True`. |
| Config/secrets | IMPLEMENTED_VERIFIED | `core/config.py` | **No hardcoded `SECRET_KEY`**; ephemeral random in non-prod; **production fails fast** if unset/short/known-bad. `.env` gitignored. **A populated local `.env` exists with 54 keys incl. real-looking API keys** (not printed); not committed. `extra="allow"`. |
| `model_config protected_namespaces` | **PARTIALLY_IMPLEMENTED** | `models`, routers | Pydantic warns `Field "model_id"/"model_type" conflicts with protected namespace "model_"`. Cosmetic but noisy; not set `protected_namespaces=()` everywhere. |
| **`CurrencyCode` closed enum** | **IMPLEMENTED_VERIFIED** (after fix) | `models` | **Was BROKEN**: enum {USD,EUR,JPY,GBP,CNY,IDR}; real seeded instruments have `CHF`,`GBP`,`JPY`,`EUR`... → `ValidationError`, `/instruments` 500. `InstrumentResponse.currency` relaxed to ISO-4217 `str`. **Fixed + test.** `CurrencyCode` still used for quote/fixed-income inputs. |
| **`/instruments/{figi}` metadata** | **IMPLEMENTED_VERIFIED** (after fix) | `routers/instruments.py` | **Was BROKEN**: single-fetch didn't `json.loads(metadata)` (stored JSON text) → `ValidationError`. **Fixed.** |
| **Indonesia-first instrument master** | **PARTIALLY_IMPLEMENTED** | `instruments`, `market_intel.domain.instrument_master` | Generic; `IDX ticker`, `ISIN`, board, delisting, historical instrument changes **NOT modeled**; no seeded IDX data in real DB; `composite_ticker`, `gics_code`. `AssetClass`. |
| AuthN/AuthZ | IMPLEMENTED_UNVERIFIED | `routers/auth.py`, `core` | OAuth2 bearer; `get_current_user`; **`type=access`** check; `is_active`; bcrypt; JWT `SECRET_KEY`; `roles` JSON; RBAC `ADMIN` exact `json.loads`; anti-IDOR `remove_position`. **No rate limiting, no lockout enforcement, no MFA-on-login verification, no token revocation/blacklist, no session invalidation on `token_version`, no refresh rotation hardening** (see repo `KNOWN_LIMITATIONS`; partly contradicted by its own "applied" notes). No automated security test suite in `tests/`. |
| Rate limiting | **NOT_IMPLEMENTED** | settings only | `RATE_LIMIT_*` read but **no middleware**. |
| Audit logging | PARTIALLY_IMPLEMENTED | `market_intel.security.audit`, `data_*` | `tool_calls` table; **not comprehensive; not wired into apps/api**. |
| `middleware/` | **SKELETON** | empty dir | no middleware registered except CORS. |
| `services/` | **SKELETON** | empty dir | logic inline in routers. |

### Market intelligence

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| Market data quotes | PARTIALLY_IMPLEMENTED | `routers/market_data.py` | yfinance direct. **Was fabricating**: `bid/ask` defaulted to `currentPrice`, `currency:"USD"` hardcoded, `volume`→0, silent `except: pass`. **Fixed honest contract.** `get_quotes` fallback `source:"unavailable"`, nulls. `symbol.replace('.US','')`. **No real-time** (`is_realtime:false`). `provider_errors` surfaced. |
| `/quotes/{figi}/history` | PARTIALLY_IMPLEMENTED (after fix) | `market_data.py` + DuckDB `adjusted_quotes` | **Was BROKEN**: `adjustment` param **silently ignored**, always adjusted `adj_*`; `interval` ignored; silent `except:pass`. **Fixed**: validate `adjustment∈{none,split,total,split_total,all}`; `interval` only `1d` (reject others); `adjustment=none` inverse-applies `adjustment_factor` on **price** (volume left as stored); `applied_adjustment`,`source`,`warnings`. **Corporate-action adjustments NOT applied to source data; `adjusted_quotes.adjustment_type='none'`, `adjustment_factor=1.0` in shipped DB; no separate unadjusted OHLC table; LIM-DATA-004 stands.** No total-return vs price-return separation. |
| `/quotes/ws/quotes` WebSocket | **PLACEHOLDER** (after fix) | `market_data.py` | Acked `subscribed` but **sends no quotes; no Redis pub/sub**. **Fixed honesty**: `streaming:false` + note. No live feed. |
| Historical prices | PARTIALLY_IMPLEMENTED | DuckDB `adjusted_quotes`(1500 rows seeded) + yfinance fallback | `raw_quotes` empty; no `normalized` OHLC unadjusted; daily only. |
| Real-time / Level-2 | **NOT_IMPLEMENTED** | — | `ENABLE_REALTIME_QUOTES` flag but no feed. |
| Market breadth / sector perf / calendar | **NOT_IMPLEMENTED** | — | no endpoints; no tables. |
| Corporate actions | **NOT_IMPLEMENTED** (scaffolding only) | `market_intel.domain`, docs | No adjusted/unadjusted correctness; no action table populated. **KNOWN_LIMITATIONS.md at root contradicts code.** |
| Instrument search | PARTIALLY_IMPLEMENTED | `/instruments` | SQL `LIKE`, `asset_class`, `exchange`; metadata parse. |

### Equity research / fundamentals

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| Company profiles | PARTIALLY_IMPLEMENTED | `/companies`, `market_intel.fundamental.company_service` | API + SQL; **no seeded IDX fundamentals**. |
| Financial statements | PARTIALLY_IMPLEMENTED | `/companies/...`, `market_intel.fundamental.financial_statements_service` | API exists; **normalization, restatements, quarterly vs YTD vs annual vs TTM, Indonesian reporting NOT implemented**; no tests. |
| Financial ratio engine | IMPLEMENTED_UNVERIFIED | `market_intel.fundamental.ratio_engine` (723 LOC) | **Not unit-tested here; not wired to API; no golden tests; no provenance.** |
| Banking-specific ratios (NIM/NPL/CAR/LDR/CASA…) | **NOT_IMPLEMENTED** | — | no Indonesian banking model. |
| Sector intelligence | **NOT_IMPLEMENTED** | `market_intel.fundamental.peer_group` | no banking-vs-industrial split. |
| Ownership / capital structure | **NOT_IMPLEMENTED** | partial models | — |

### Valuation

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `DCFEngine` FCFF | **IMPLEMENTED_VERIFIED** | `market_intel.valuation.engine.DCFEngine` | `Decimal(28)`; Gordon + exit-multiple; `wacc>terminal_growth`; **no double-count cash; `EV-net_debt`; no clamp negative FCFF; no `(1+g)` double-apply; rejects invalid**; **golden test `tests/unit/test_dcf_correctness.py`**. **API `/valuation/runs` was fabricating PENDING — see below.** |
| `POST /api/v1/valuation/dcf` | **IMPLEMENTED_VERIFIED** (new) | `routers/valuation.py` | **Real synchronous DCF**; exact decimal strings; `422` invalid; provenance note. Requires auth. |
| `POST /valuation/runs` | **was BROKEN/PLACEHOLDER → honest** | `routers/valuation.py` | **Was**: `run_id`+`PENDING`, `GET /runs/{id}` always 404. **Now `501`** (no model registry/async run pipeline). |
| `GET /valuation/models`,`POST /models`,`GET /runs`,`GET /runs/{id}` | **PLACEHOLDER/PARTIALLY** | `routers/valuation.py` | `[]`, `501`, empty list, `404`. Honest but **no model store**. |
| `WACCCalculator`, `DDMEngine` (Gordon/H/two-stage), `ComparableAnalysis`, `PrecedentTransactions`, `SumOfTheParts`, FCFE, Residual Income | PARTIALLY_IMPLEMENTED | `market_intel.valuation.engine` | DCF_FCFE/Residual-Income/SOTP `SumOfTheParts` partial; **`PrecedentTransactions` bug-prone; not API-wired; `DDM h_model` `not all([...])` rejects `g=0`; not fully golden-tested**. |
| Sensitivity / scenario analysis | **NOT_IMPLEMENTED** | fields exist | `ValuationRunRequest.sensitivity`,`scenarios` accepted; never computed. |

### Quantitative research

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `market_intel.quant.*` | IMPLEMENTED_UNVERIFIED | `distributions`, `factor_models`, `monte_carlo`, `optimization`, + `trading.backtest`, `portfolio.domain` | substantial LOC; **not tested here beyond portfolio ledger; not API-wired; no golden tests; no look-ahead/survivorship proof**. |
| `Portfolio` ledger | **IMPLEMENTED_VERIFIED** | `market_intel.portfolio.domain.Portfolio` | BUY consumes cash+costs once; SELL receives minus costs; **`tests/unit/test_portfolio_ledger.py`**. |
| Backtesting | IMPLEMENTED_UNVERIFIED | `market_intel.trading.backtest`, `test_execution_simulator` | `ExecutionSimulator` tested; **event-driven completeness, corporate actions, survivorship, walk-forward NOT verified**; **LIM-FM-006/007 stand**. |
| `quant-core`,`quant-finance` packages | **SKELETON** | empty `src` | real code is `market_intel.quant`. |
| Optimization (mean-var/min-var/max-Sharpe/risk-parity/HRP/Black-Litterman) | IMPLEMENTED_UNVERIFIED | `market_intel.quant.optimization` (+cvxpy dep) | not tested/not wired. |
| `tests/property`,`tests/contracts`,`tests/e2e`,`tests/integration` | **SKELETON** | empty | only `tests/unit` (51→**63→65+** after changes) has tests. |

### Risk

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `VaREngine` Historical/Parametric/EWMA/MonteCarlo/Cornish-Fisher/EVT + ES + component + Kupiec/Christoffersen + Basel | IMPLEMENTED_UNVERIFIED | `market_intel.risk.var_engine` (754 LOC) | **not tested here; not API-wired**; **needs price history; none guaranteed.** |
| `POST /risk/var/calculate` | **was PLACEHOLDER → honest** | `routers/risk.py` | **Was `result_id`+`PENDING`, never computes. Now `501`.** |
| `GET/POST /risk/var/models`, `GET /var/results*` | PARTIALLY_IMPLEMENTED | `routers/risk.py` + `var_models`/`var_results` | model CRUD real SQL; **no computation pipeline**; `VaRModelResponse(**dict(row))` fragile. |
| `POST /risk/stress-tests` | **was `501`** | honest | `StressTestingEngine` exists in `market_intel`, **not wired**. |
| `StressTestingEngine` | IMPLEMENTED_UNVERIFIED | `market_intel.risk.var_engine` | historical/hypothetical scenarios; not tested. |
| `portfolio-risk` package | **SKELETON** | empty | real code in `market_intel`. |
| Portfolio API `/portfolios` | PARTIALLY_IMPLEMENTED | `routers/portfolios.py` | SQL CRUD positions/transactions; **`remove_position` anti-IDOR; reconciliation to ledger not enforced at API; no risk hook**. |

### Fixed income

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `BondPricer` | **IMPLEMENTED_VERIFIED** (fixes) | `market_intel.fixed_income.analytics` | `price_from_yield`, `yield_from_price`(brentq, no silent 0, raises), `duration`(Macaulay/Modified), `convexity`, `dv01`. **Was**: `dv01` **ignored `settlement_date`**; `_year_fraction` **ignored THIRTY_360/THIRTY_E_360**; **`key_rate_duration` returned silently-zeroed map**. **Fixed + tests.** `bond_pricing.py` **`__all__` referenced undefined `create_bond_pricer`** → `from ...bond_pricing import create_bond_pricer` failed. **Fixed.** |
| Day-count | PARTIALLY_IMPLEMENTED | `Bond.year_fraction` | ACT/360, ACT/365, 30/360, 30E/360, ACT/ACT(365.25 simplified); **not full ISDA ACT/ACT; `_year_fraction` now delegates**. |
| `GET /fixed-income/bonds*` | PARTIALLY_IMPLEMENTED | `routers/fixed_income.py` + `bonds` table | SQL; **no seeded bonds**. |
| `GET /bonds/{figi}/analytics` | **was `501`** | honest | `BondPricer` exists, **not wired**; needs price/yield + full terms. |
| `YieldCurveBuilder` | **IMPLEMENTED_VERIFIED** (honest) | `market_intel.fixed_income.analytics` | LINEAR real interpolation; **NELSON_SIEGEL/SVENSSON/CUBIC_SPLINE → `NotImplementedError`; no fabricated curve; no full bootstrapping; `tests/unit/test_yield_curve_honest.py`**. |
| `GET /fixed-income/curves*`, `/interpolate` | PARTIALLY/was `501` | `routers/fixed_income.py` | curves SQL; **`/interpolate` `501`**; `YieldCurveBuilder` not wired. |
| `fixed-income` package | **SKELETON** (package empty) | real code in `market_intel.fixed_income` | — |

### Macro / news

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `market_intel.macro.*`, `news*` | IMPLEMENTED_UNVERIFIED | `macro.calendar`,`news`,`news_pipeline`; DuckDB `macro_observations`,`daily_news_sentiment` | not tested; not API-wired; **no real macro provider verified; no revision history; no publication-vs-reference separation enforced**; **no `/macro` router**. |
| News intelligence | IMPLEMENTED_UNVERIFIED | `market_intel.macro.news*`,`news-intel`(empty) | sentiment secondary; **not a trading signal**; no dedup verified. |
| `macro-intel`,`news-intel` packages | **SKELETON** | empty | — |

### Derivatives

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `market_intel.derivatives.*` BSM + binomial + Greeks | IMPLEMENTED_UNVERIFIED | `option_pricing`,`analytics` | **BSM European; binomial CRR American (claimed); constant vol; LIM-FM-001/002**; not tested here. |
| `/api/v1/derivatives` | PARTIALLY/was `501` | `routers/derivatives.py` | option CRUD; **`.../greeks` `501`, `.../price` `501`**; `derivatives` package empty. |

### AI research intelligence

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `erin.ai_intelligence` agents | **IMPLEMENTED_VERIFIED** (structure) | `agents/*`, `knowledge_base` | `tests/unit/test_agents.py` (9). **Skeletons; no LLM; no RAG retrieval quality; no citation verification; no prompt-injection defense proof.** |
| `market_intel.ai.rag`/`assistant`/`tools` | IMPLEMENTED_UNVERIFIED | `market_intel.ai.*` | **not wired into `apps/api`; `erin.market_intel` not a declared `apps/api` dependency (added).** `ToolExecutor` SELECT-only + SSRF guard; **`_query_database` reads any table incl. `users`; no `_execute_python` (claim in root `KNOWN_LIMITATIONS.md` is stale).** |
| `/api/v1/ai/rag/query` | **was `501`** | honest | no RAG. |
| `/api/v1/ai/tools/execute` | **was PLACEHOLDER→honest** | `routers/ai.py` | **Was `call_id`+`PENDING`. Now `501`.** `/tools` reads `tool_definitions`; `tool_definitions` empty; **no sandbox.** |
| `/api/v1/ai/reports/generate` | **was PLACEHOLDER→honest** | **Now `501`.** | no generator. |
| `/api/v1/ai` no LLM | **NOT_IMPLEMENTED** | keys read; **no API call**. | no fabricated AI output. |
| `market_intel.security` (auth/audit/crypto/hardening/penetration) | IMPLEMENTED_UNVERIFIED | not wired to apps/api. |

### Data intelligence engine

| Feature | Status | Real implementation | Notes |
|---|---|---|---|
| `erin.data_core.source_registry` | IMPLEMENTED_VERIFIED | `tests/unit/test_source_registry.py` | provider registry. |
| `erin.data_core.integrity` | IMPLEMENTED_VERIFIED | `tests/unit/test_integrity_engine.py` | provenance/hash integrity. |
| `erin.data_core.document_pipeline` | IMPLEMENTED_VERIFIED | `tests/unit/test_document_pipeline.py` | ingestion/chunk; not RAG-wired. |
| `erin.data_core.connectors`,`discovery_engine` | IMPLEMENTED_UNVERIFIED | not app-wired. |
| `erin.data_infra.ingestion`,`quality`,`storage` | IMPLEMENTED_UNVERIFIED | pipeline/scheduler; `validator`; sqlite/duckdb/parquet/lancedb shims. | **not run against live providers.** |
| Provenance fields | PARTIALLY_IMPLEMENTED | `raw_quotes`,`normalized_quotes`,`adjusted_quotes`,`macro_observations`, data-core | **not universal; not exposed in API responses.** |
| Data reconciliation / quality engine | IMPLEMENTED_UNVERIFIED | `data_infra.quality.validator`, `data_core.integrity` | **no cross-provider reconciliation wired; LIM-DATA-005.** |
| Provider permissions/licensing | **DOCUMENTATION_ONLY** | `DATA_LICENSE_REGISTER.md`, `docs`, repo `RESOURCE_POLICY` | **no runtime enforcement; yfinance unofficial; no IDX licensed feed.** |

### Portfolio / API misc

`POST /valuation/*`, `/risk`, `/portfolios`, `/watchlists`, `/workspace`, `/admin`, `/data_health`, `/auth`. `/workspace` `POST` `501`. `/admin`. `GET /portfolios`. Portfolio accounting reconciliation at API not enforced. `test_portfolio.py` at repo root trivial.

---

## 3. Critical defects (ranked)

1. **App cannot start.** `apps/api/src/erin/api/routers/__init__.py`: `from .portfolio import router as portfolio_router` → `ModuleNotFoundError: erin.api.routers.portfolio`. `main.py` imports `routers`. **Fixed → `.portfolios` / `portfolios_router`.** *Phase 1.*
2. **`~` DB paths not expanded.** `Path(settings.SQLITE_PATH)` + `.env` `SQLITE_PATH=~/...` → literal `ERIN/~/.erin/data/erin.db`, **silently shadowing the real DB with an empty one** (observed; created stray `~` dir). Same DuckDB. Data loss-like. **Fixed `expanduser+resolve`.** *Phase 1.*
3. **Fabricated market data.** `bid/ask` defaulted to `currentPrice`, `currency:"USD"` hardcoded, `volume/bid_size→0`, `last→0`. Violates non-negotiable rules 7–11. **Fixed honest contract.** *Phase 1 + Financial.*
4. **Silent error swallowing.** `except Exception: pass` in market-data paths; provider failure indistinguishable from no data. **Fixed (`provider_errors`,`warnings`,`source`).**
5. **`adjustment` / `interval` silently ignored** in `/quotes/{figi}/history`; always adjusted; `adjustment="none"` returned adjusted. **Do-not-mix rule.** **Fixed.**
6. **Fake async placeholders.** `POST /valuation/runs`, `POST /risk/var/calculate`, `POST /ai/tools/execute`, `POST /ai/reports/generate` returned `PENDING`/`run_id`/`report_id`/`call_id` that **can never complete**; follow-up GETs always `404`. **Fixed → honest `501`.**
7. **`key_rate_duration` returns silently-zeroed map.** **Fixed `NotImplementedError`.**
8. **`dv01` ignores `settlement_date`.** **Fixed.**
9. **Day-count `_year_fraction` ignores THIRTY_360/30E/360/ACT_ACT_ISDA.** **Fixed delegation.**
10. **`bond_pricing.py __all__` references undefined `create_bond_pricer`.** **Fixed.**
11. **DuckDB `INSTALL` offline crash.** **Fixed.**
12. **`CurrencyCode` closed enum rejects real instruments (`CHF`, etc.).** **Fixed open ISO string.** **`/instruments/{figi}` metadata not parsed.** **Fixed.**
13. **`routers/__init__.py` `__all__` `portfolio_router`, no `data_health`.** **Fixed.**
14. **Ruff config invalid for pinned ruff 0.4.3** (`quote-style`/`indent-style`/`skip-magic-trailing-comma`/`lint.*` placement). **`ruff check` could not run.** **Fixed restructure.**
15. **No DB migrations;** `CREATE TABLE IF NOT EXISTS`; no versioning; `sqlite_transaction` `commit()` on autocommit; no backup-restore proof.
16. **No API rate limiting;** incomplete auth hardening; `_query_database` reads any table (not app-wired). 
17. **No frontend tests** (`pnpm test` → no test files); `pages/` empty; **`@erin/ui-core`** package present; many UI controls map to `501`.
18. **Documentation contradictions** (see §4).

## 4. Architecture discrepancy report (docs vs reality)

- **"PostgreSQL + Kafka + Redis Cluster + ClickHouse"** (many root docs; `SECURITY_THREAT_MODEL`, `infrastructure/`, `docker-compose`) vs **actual SQLite + DuckDB; no Redis client; no Kafka; no ClickHouse.** Check `docker-compose.yml`. 
- **"Phase 15 distributed/microservices"** vs **single-process modular monolith.**
- **`KNOWN_LIMITATIONS.md`** claims `_execute_python` shipped / `market_intel.ai.tools` unsafe vs **no `_execute_python` in code** (guards added); claims corporate actions skeleton vs **not implemented** (still true); claims `type=access/is_active/...applied` in one place and contradicts in another.
- **`FEATURE_REGISTRY`/`COMPLETE_AUDIT`/`IMPLEMENTATION_STATUS`** claim phases "complete" vs **many `501`, empty packages, no tests.**
- **`apps/desktop/src/pages` empty** vs UI docs; **`apps/api services/middleware` empty.**
- **Empty `packages/*`** (derivatives/fixed-income/quant-core/quant-finance/macro/news/portfolio-risk/governance/shared-types/ai-core/ui-core/workspace) vs architecture diagrams naming bounded contexts; real code in `market_intel`.
- **`get_duckdb_db` truncated `finally:`** — actually complete; not a defect (noted to avoid false positive).
- **`PRODUCT` monetization** docs vs **no authz tiers/payments.**

## 5. Security vulnerabilities (baseline + fixes)

- **`SECRET_KEY` hardcoded fallback** historically; **currently** ephemeral + prod fail-fast. (verified `config.py`)
- **`.env` gitignored**; populated local `.env` w/ real keys exists (not committed; not printed). `.gitleaks.toml` present; **no proof secrets scanning run.**
- **`SQLITE_PATH=~` bug** could scatter DB; **fixed.**
- **SQL:** apps/api uses **parameterized** queries (`?`); `LIKE %..%` user search (no wildcard escaping → mild); `sqlite_transaction`; `metadata json`. `market_intel.ai.tools._query_database` SELECT-only filters (not app-wired) still can `SELECT` `users`. 
- **No SSRF in apps/api yfinance** (hardcoded `query1.finance.yahoo.com`); `market_intel.ai.tools._http_request` SSRF guard (not app-wired).
- **No rate limiting;** no lockout; **`model_id` protected-namespace warnings;** no security tests; no `pip-audit`/`bandit` run here. **No regulatory claims.**

## 6. Financial methodology problems

- `get_real_time_quotes` fabrication; `adjustment` ignored; **no total-return vs price-return separation; no corporate-action adjustment in data.**
- `_year_fraction` day-count; `dv01` settlement; `key_rate_duration`; `ACT/ACT` simplified 365.25; accrued interest simple actual; **no full curve bootstrapping; no holiday calendar.**
- DCF conventions verified but **no working-capital timing, no terminal reinvestment, no stub, no mid-year; single WACC; no scenario.**
- `PrecedentTransactions`, `SumOfTheParts`, `DDM h_model`, `ComparableAnalysis` **not fully tested.**
- `Decimal(28)`; ratio engine **not golden-tested**; **`float()` in VaR `to_dict`.**
- **`market_intel.ai` must not override deterministic calcs — true today (no LLM); keep.**

## 7. Data quality problems

- Real DB `~/.erin/data/erin.db`: **`instruments` count 0** (real!); seeded data only in accidental shadow `~`; DuckDB `adjusted_quotes` 1500 `adjustment_type=none`,`factor=1`; `raw_quotes` empty. **LIM-DATA-004/005.**
- **No freshness/staleness checks in API;** `timestamp` retrieval vs provider time not normalized; `is_realtime:false` now explicit; **no `known-limitations` in payloads except new warnings.**
- **No corporate-action pipeline; no reconciliation; no provenance in responses; no license enforcement.**
- **`macro_observations`** has `revision`,`published_at` but **not wired**; no revision history API.

## 8. Performance risks

- **DuckDB `memory_limit=2GB`, `threads=4`** hardcoded; **SQLite `cache_size=-32768`; WAL.** On 8GB target, combined + Python + frontend tight. **No `MAX_MEMORY_MB` enforcement** (`6000` read, unused). 
- `get_real_time_quotes` **sequential per-symbol** `yf.Ticker.info` (slow); no cache; no batch. **No streaming; full `hist` into memory.** 
- **No bounded caches; no `diskcache` use in API; no retention; no storage quota; no cleanup.** 
- **No background-job concurrency bound** in app (`MAX_CONCURRENT_JOBS` read, unused). 
- **Frontend** no virtualization details. **Rust/Tauri** unused domain. **No measured benchmarks here.** `tests/benchmarks` + `.benchmarks` empty. **No performance evidence produced.**

## 9. Technical debt

- `services/`/`middleware/` empty; logic in routers. 
- `erin.market_intel` real code **not declared `apps/api` dependency** until added; **API doesn't use its adapters/engines**; `erin-api` installed name vs `apps.api`. 
- **`sqlite_transaction` opens separate conn** from `get_sqlite_db` (nested). 
- `datetime.utcnow()`. `date.today()`. `Decimal(str(...))`. 
- `secrets`/unused imports; `Optional` dup. 
- **`Packages`/`__init__` confusion; `packages/__init__.py`.** 
- **`ruff`/`mypy strict` not clean.** 
- **`final_verification.py`, `test_portfolio.py`, `commit_msg.txt`, `commit_readme.txt`, `~`, `.benchmarks`, `erin.egg-info`, stray `ERIN/~`.** 
- **~50 root docs contradictory.**

## 10. Business risks

- **No licensed Indonesia (IDX/OJK/BI/BPS) data;** yfinance unofficial + delayed; **no real-time;** commercial-use unverified. **No provider registry runtime.** 
- **Many advertised features are `501`/empty;** risk. 
- **No authz tiers; no payments; no compliance assessment;** monetization is hypothesis. 
- **No backup-restore proof; no migrations;** single-node. 
- **AI hype vs no LLM/RAG;** no evidence/citation pipeline. 
- **Indonesia-first not realized** in data.

---

## 11. Recommended implementation order (refined; matches master Phase order)

**Phase 1 (done here):** audit; backup; **startup fix; `~` fix; DuckDB offline; honesty fixes (no fabrication, no fake PENDING, no silent swallow); adjustment/interval; currency/metadata; bond fixes; ruff config; regression tests; app-import smoke.**

**Phase 1.5 Stabilization (next):** versioned migrations + `schema_version`; `services/` layer; stop nested `sqlite_transaction`; `protected_namespaces=()`; lint/type clean changed files; provider-error→HTTP semantics; CI run pytest+frontend typecheck+ruff+`pip-audit`/`bandit`; **remove or quarantine stray `~`; verify backup restore.**

**Phase 2 Architecture:** depend `apps/api→erin-market_intel/data-core`; **route through `market_intel.adapters` registry** not direct yfinance; standardized error envelope; `middleware`; `sqlite3`→SQLAlchemy/`aiosqlite` consistent; DuckDB memory config.

**Phase 3 Data foundation:** corporate actions + adjusted/unadjusted pipelines; raw+normalized separation; provenance in responses; reconciliation; quality checks machine-readable; freshness; **Indonesia (IDX/OJK/BI/BPS) adapters behind licensing checks.** 

**Phase 4 Financial correctness:** golden tests for DCF/WACC/DDM/SOTP/ratios/corporate-actions/portfolio/VaR/ES/duration/backtest; **wire `BondPricer`, `VaREngine`, `StressTestingEngine`, ratio engine to API**; full day-count + bootstrapping; fix `PrecedentTransactions`; quarterly/YTD/TTM normalization. 

**Phase 5+ Quant/risk/Indonesia/AI/UX/hardening** per master.

---

## 12. Baseline test evidence (actual runs here)

- **Python (`pytest`, `.venv`, `tests`, no cache):** 
  - Baseline pre-changes: **51 passed** (`tests/unit`, incl. `test_dcf_correctness`, `test_portfolio_ledger`, `test_yield_curve_honest`, `test_integrity_engine`, `test_agents`, …) in ~9–11s. (Earlier stray duplicate process killed; not a test failure.)
  - After Phase-1 fixes + new `tests/unit/test_phase1_stabilization.py`: **63 passed** (51+12), then **65 passed** (+2 valuation), targeted **18 passed**. Full re-run `tests -q -o addopts=''`: **65 passed**. `addopts` has `-v --strict...`.
  - `tests/property`,`tests/contracts`,`tests/e2e`,`tests/integration`: **empty** (0 collected).
- **App smoke:** `from erin.api.main import app` **failed before** (`ModuleNotFoundError: erin.api.routers.portfolio`); **OK after** (94 routes). `TestClient` `/health` 200; `/instruments` 200; `/history` 200; DCF endpoint; 501s. 
- **`uv sync`** initially removed `erin-api`+`fredapi`; **restored** via `uv pip install -e . -e apps/api -e packages/{market-intel,data-core,data-infra,ai-intelligence}` + `fredapi`. **venv must be re-installed on clean checkout; `tests/conftest.py` makes `pytest` work regardless.**
- **Ruff:** `ruff check` **could not parse pyproject** (invalid fields); **config fixed**; remaining **pre-existing** lint errors (unused imports etc.) not all resolved (not blocking; not my Phase-1 scope). 
- **Mypy strict:** not run clean; not gated. 
- **Frontend:** `pnpm typecheck` **OK**; `pnpm test` **no test files found (exit 1)**; `apps/ui-core` no tests; **`pages/` empty.** `pnpm build` not fully run here. 
- **`ruff`/`mypy`/`bandit`/`pip-audit`/`semgrep`/`pre-commit` configured but not producing a clean gate.**

### Reproduce baseline
```bash
cd ERIN
uv sync && uv pip install -e . -e apps/api -e packages/market-intel -e packages/data-core -e packages/data-infra -e packages/ai-intelligence fredapi
.venv/bin/python -m pytest tests -q -o addopts=''
.venv/bin/python -c "from erin.api.main import app; print(len(app.routes))"
(cd apps/desktop && pnpm typecheck)
```

---

## 13. Changes implemented (this audit session)

**Fixed code (small, grouped, tested; no unrelated rewrites):**
- `apps/api/src/erin/api/routers/__init__.py` — `.portfolio→.portfolios`, `portfolio_router→portfolios_router`, (+`data_health` import present in `main`).
- `apps/api/src/erin/api/core/database.py` — `expanduser+resolve` SQLite/DuckDB; DuckDB `INSTALL/LOAD` offline-safe.
- `apps/api/src/erin/api/models/__init__.py` — `InstrumentBase.currency: CurrencyCode→str` (ISO-4217, no reject); kept `CurrencyCode`.
- `apps/api/src/erin/api/routers/instruments.py` — `get_instrument` parses `metadata`.
- `apps/api/src/erin/api/routers/market_data.py` — honest quotes (no fabricated bid/ask, no USD, nulls, `is_realtime:false`, `provider_errors`); `/history` honor `adjustment`+`interval`, no silent swallow, `applied_adjustment`/`source`/`warnings`, inverse-apply factor on price; WebSocket honesty. (`HTTPException` used.)
- `apps/api/src/erin/api/routers/valuation.py` — `POST /runs` honest `501` (was fake PENDING); **`POST /dcf` real `DCFEngine`, decimal-string, validation**; removed `secrets`.
- `apps/api/src/erin/api/routers/risk.py` — `POST /var/calculate` honest `501`.
- `apps/api/src/erin/api/routers/ai.py` — `/tools/execute` honest `501`; `/reports/generate` honest `501`; removed `secrets`.
- `packages/market-intel/src/erin/market_intel/fixed_income/analytics.py` — `_year_fraction`→`Bond.year_fraction`; `dv01` settlement; `key_rate_duration`→`NotImplementedError`; unused removal.
- `packages/market-intel/src/erin/market_intel/fixed_income/bond_pricing.py` — re-export `create_bond_pricer`; trailing newline.
- `apps/api/pyproject.toml` — note `erin-market_intel` available; (dep added at venv level; see restore cmd). 
- `pyproject.toml` — restructure `[tool.ruff]`→`[tool.ruff.lint]`/`[tool.ruff.format]`; remove invalid fields.
- **Tests:** `tests/unit/test_phase1_stabilization.py` (**14 tests**). 
- **Docs:** this `docs/audit/BASELINE_AUDIT.md` + required `docs/**` deliverables (see `docs/`).

**No user data deleted; no migration; no destructive refactor; `git` tree was clean; backup taken.**

---

## 14. What is NOT yet proven (honest)

No licensed live data; no real-time; no corporate-action-correct adjusted series in data; no migrations; no backup-restore test; no security scan gate; no perf measurements; no frontend tests; no E2E/property/contract/integration tests; no LLM/RAG evidence pipeline; many `501`. **Status: EXPERIMENTAL/ALPHA, not BETA/PRODUCTION.** See `docs/limitations/KNOWN_LIMITATIONS.md` + `docs/testing/VERIFICATION_REPORT.md`.
