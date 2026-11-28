# ERIN

**Enterprise Research, Investment & Intelligence Network.**

A local-first financial intelligence platform: a **FastAPI** backend + **Tauri 2 / React 18** desktop frontend + namespace-package domains, backed by **SQLite + DuckDB**. Deterministic financial engines; honest data labeling; **no fabricated market data; no real-time; no licensed feed.**

> **Status: `PUBLIC_ALPHA` (controlled).** ERIN is genuinely usable for **local research-grade analysis with explicitly-labeled, delayed, unverified-commercial data**, but it is **not** production-ready, not Bloomberg-equivalent, provides **no investment advice**, and has known limitations. See **[Limitations](#limitations)** + `docs/limitations/KNOWN_LIMITATIONS.md`. **Not `PRODUCTION_READY`.**

---

## 1. Project identity

- **Name:** ERIN (Enterprise Research, Investment & Intelligence Network).
- **One-liner:** local, source-attributed financial research with reproducible `Decimal` calculations and honest "unknown = null" data semantics.
- **Release status:** `PUBLIC_ALPHA`. Version `0.1.0`. (CHANGELOG historical note says 1.0.0 internally; project is pre-1.0; we use `0.x`.)

## 2. Product overview

ERIN helps you **search instruments, inspect company/bond data, view delayed price history, read financials, run deterministic valuation (DCF), and analyze portfolios** with clear provenance and explicit limits. It deliberately **does not** invent numbers, present delayed data as real-time, require proprietary infrastructure, or claim institutional licensing. Primary market: Indonesian retail/independent analysts/researchers (**hypothesis; no licensed IDX feed**), plus global research users on free sources.

## 3. Feature overview (only what actually works; honest status)

**Available** (implemented + tested here):
- **App startup** (`apps.api.main:app`, `init_db`, versioned `schema_version` migrations). 
- **Instrument search + profile** (`GET /api/v1/instruments`, `/{figi}`, `/aliases`); open ISO-4217 currency; `metadata` parsed. (Seed DB may be empty.)
- **Market quotes** (`GET /api/v1/quotes`): **delayed `yfinance`**, honest nulls, `source`, `provider_timestamp`, `provider_errors`, **`is_realtime=false`**; never fabricated bid/ask/currency/0.
- **Price history** (`GET /api/v1/quotes/{figi}/history`): `1d`, honest **`adjustment` (`none|split|total|...`)**, `applied_adjustment`, `source`, `warnings`, **no silent ignore**, **no corporate-action-adjusted data in source**. 
- **Company** (`/api/v1/companies`); **watchlists** (`/api/v1/watchlists`, SQL persist); **portfolios** (`/api/v1/portfolios`, SQL; anti-IDOR); **auth** (OAuth2, `SECRET_KEY`, bcrypt, RBAC); **admin**; **data-health**.
- **Deterministic valuation:** **`POST /api/v1/valuation/dcf`** — real `DCFEngine` FCFF, `Decimal(28)`, Gordon/exit-multiple, `wacc>g`, `EV-net_debt`, no cash double-count, exact decimal-string, `422`. **Golden-tested.** `market_intel.valuation.engine` (`WACC`,`DDM`,`Comps`,`SOTP`) **library, not all wired**.
- **Fixed income library** `BondPricer` (`price/yield`,`duration`,`convexity`,**`dv01`**, day-count; `key_rate_duration` raises; honest `YieldCurveBuilder` LINEAR, NS/Svensson/spline `NotImplementedError`); **not fully API-wired**.
- **Portfolio ledger** `Portfolio` (BUY/SELL cash + costs once) **tested.** 
- **Risk library** `VaREngine` (Historical/Parametric/EWMA/MC/CF/EVT+ES+backtest) **not app-wired.** 
- **Versioned migrations** `schema_version`.
- **Desktop UI** (Tauri/React) `pnpm typecheck`; **`pages/` empty; no frontend tests.**

**Beta:** deterministic engines partly library-only; auth hardening partial. 
**Experimental:** `erin.ai_intelligence` agents; `market_intel.ai`. 
**Planned / NOT implemented (`501` honest or absent):** real-time/Level-2; **corporate actions; adjusted data; reconciliation; licensed IDX/OJK/BI/BPS; Indonesian accounting; banking ratios; `POST /valuation/runs`; `/risk/var/calculate`; `/risk/stress-tests`; `/fixed-income/bonds/{figi}/analytics`; `/fixed-income/curves/{id}/interpolate`; `/derivatives/*`; `/workspace` POST; `/ai/*`; key-rate-duration; full curve bootstrapping; screener-on-fundamentals; frontend tests; PostgreSQL.** No dead buttons added; unimplemented endpoints return honest `501`, not fake success. `GET /valuation/models` returns `[]`. `GET /risk/var/results*` reads tables (empty).

## 4. Screenshots

**No screenshots are included.** We do not ship fake screenshots or claim a mockup is the real product. To contribute genuine screenshots: run ERIN, capture the actual UI, add to `docs/images/`, reference here. (UI itself has `pages/` empty; not marketing-ready.)

## 5. Architecture (actual)

- **Frontend:** React 18 + Tauri 2 + Vite + TS + Radix + TanStack Query + lightweight-charts. `apps/desktop`. No business logic in Rust. `pages/` empty. No `VITE_API_BASE_URL` default → `/api/v1`. 
- **Backend:** Python 3.12 FastAPI `apps/api` (`erin.api`). `middleware/` rate-limit; `services/` empty; routers. OAuth2. `schema_version` migrations. **Single process.** 
- **Domains:** `erin.*` PEP-420 namespace packages; **substantive:** `erin.market_intel`,`erin.data_core`,`erin.data_infra`,`erin.ai_intelligence`,`erin.core`; **empty scaffolding:** `derivatives`,`fixed-income`,`quant-core`,`quant-finance`,`macro-intel`,`news-intel`,`portfolio-risk`,`governance`,`shared-types`,`ai-core`,`ui-core`,`workspace`. Only `POST /dcf` wires `erin.market_intel`; apps/api can import it. 
- **Data providers:** `erin.market_intel.adapters`(yfinance/openbb/fred/alpha_vantage/sec_edgar) + `erin.data_core.connectors`; **apps/api uses `yfinance` directly**; optional external **OpenBB**. **No licensed IDX.** 
- **Database:** **SQLite** `~/.erin/data/erin.db` (WAL/FK, `expanduser`); **DuckDB** `~/.erin/data/erin_analytics.duckdb`; `raw/normalized/adjusted_quotes`; Parquet; optional LanceDB. **Not PostgreSQL.** `docker-compose` offers **unused Redis**. 
- **Rust:** Tauri shell. **`infrastructure/` k8s/helm/terraform not wired.**
- See `docs/architecture/*`, `docs/standards/LEAN_SCALABLE_ENGINEERING_STANDARD.md`, `docs/audit/BASELINE_AUDIT.md`, `docs/architecture/ADR.md`.

## 6. Technology stack (actual)

- **Backend:** Python 3.12, FastAPI 0.111, uvicorn, pydantic v2, `Decimal`, sqlite3, DuckDB 1.0, `yfinance`, `fredapi`, `scipy`,`numpy`,`statsmodels`,`cvxpy`,`quantlib`,`arch`,`sqlalchemy`,`alembic`. 
- **Financial:** `erin.market_intel` `DCFEngine`,`WACCCalculator`,`DDMEngine`,`BondPricer`,`YieldCurveBuilder`,`VaREngine`,`StressTestingEngine`,`Portfolio`,`ExecutionSimulator`, ratio engine. 
- **Frontend:** React 18, Tauri 2, Vite, TS, Radix UI, TanStack Query, zustand/jotai, lightweight-charts. 
- **AI:** `erin.ai_intelligence`,`market_intel.ai`; **no LLM call in shipped API; `/ai` `501`.** Keys read, unused. 
- **Tests:** pytest 8 + pytest-asyncio + hypothesis; vitest (no tests). 
- **Tooling:** uv, ruff 0.4.3, mypy strict (not clean), pnpm 12. `bandit/pip-audit/semgrep/gitleaks/pre-commit` configured. 
- **Not used:** PostgreSQL, Kafka, ClickHouse, real-time, PG/Supabase. **Redis** compose-only.

## 7. Installation (tested native; no fake simplicity)

**Prerequisites:** **Python 3.12**, **uv** (`https://astral.sh/uv`), **Node 22+**, **pnpm 12**, **Git**. (Rust/stable + Tauri system deps **only** if building the desktop app; not needed for API+web.) No required external services for SQLite/DuckDB local; optional OpenBB separate. 

```bash
git clone https://github.com/itlearningforreza-source/Erin.git ERIN
cd ERIN

# Python env + workspace packages
uv sync
uv pip install -e . -e apps/api \
  -e packages/market-intel -e packages/data-core -e packages/data-infra -e packages/ai-intelligence \
  fredapi

# (We verified `uv sync` ALONE is not sufficient on a bare venv; restore explicitly.)

# Configure (no real secrets in repo)
cp .env.example .env        # then set SECRET_KEY (see §8); do NOT commit .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # paste into SECRET_KEY

# Frontend
pnpm install --frozen-lockfile   # or `npm install` in apps/desktop; node_modules
```

**Run backend (API):**
```bash
# from repo root; `init_db` creates SQLite + `schema_version` + runs migrations
uv run uvicorn erin.api.main:app --host 127.0.0.1 --port 8000
# or: .venv/bin/python -m uvicorn erin.api.main:app --host 127.0.0.1 --port 8000
# `apps.api.main` runs uvicorn :8000 (reload) if executed as __main__
```
- API docs `http://127.0.0.1:8000/api/docs`. `GET /health` readiness (app+SQLite+`schema_version`; no provider); `GET /health/live`. 
- **DB init** `init_db()` on lifespan; **idempotent; versioned; no destructive;** no separate `alembic upgrade` required for baseline (we don't require it). 
- **Restart** safe; SQLite WAL; **no corruption guarantee for concurrent multi-writer; not PG.**

**Run frontend:**
```bash
pnpm dev            # apps/desktop (Vite; Tauri optional)
# or `pnpm --filter @erin/desktop dev`
# desktop: `pnpm tauri dev` (needs Rust + Tauri system deps)
```
Frontend `VITE_API_BASE_URL` (default `''`→`/api/v1`). 

**Docker:** `docker-compose.yml` provides **only optional Redis** (not used); app itself **not** containerized for public use here; **no verified Docker quickstart.** Native above. (`infrastructure/` not wired.)

**Health/shutdown:** `GET /health`. Ctrl-C graceful. Restart idempotent `init_db`. **Not fully proven.**

### Acceptance honesty
Fresh-clone clean-room reinstall **not fully proven in this environment**; tested on the provided `.venv`. `tests/conftest.py` makes `pytest` work by adding all `src` roots regardless of install. Missing config → `SECRET_KEY` fail-fast in production / ephemeral in dev; clear errors. No undocumented manual config for local SQLite beyond `SECRET_KEY`.

## 8. Configuration (`.env`; no real secrets; `.env` gitignored)

Full list `.env.example`. **Required for any run:** none in `development` (ephemeral `SECRET_KEY` generated; tokens invalidated on restart). **Required for `production`/`DEBUG=false`:** `SECRET_KEY` ≥32 strong (not known-bad). **`APP_ENV`,`APP_DEBUG`,`APP_HOST`,`APP_PORT`,`APP_WORKERS`.** 

**Database:** `SQLITE_PATH` (`~` expanded; default `~/.erin/data/erin.db`), `DUCKDB_PATH`, `PARQUET_DIR`, `LANCE_DB_PATH`. 

**Security:** `JWT_ALGORITHM`,`JWT_EXPIRE_MINUTES`,`REFRESH_TOKEN_EXPIRE_DAYS`,`PASSWORD_*`. **No `SECRET_KEY` default; `.env` not committed; known-bad rejected.** 

**Providers (optional; not required for honest empty/unavailable):** `YFINANCE_ENABLED`, `FRED_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `POLYGON_API_KEY`, `TWELVE_DATA_API_KEY`, `FINNHUB_API_KEY`, `IEX_CLOUD_API_KEY`, `OPENBB_BASE_URL`,`OPENBB_API_KEY`, `SEC_EDGAR_USER_AGENT`. **Apps/api yfinance works without key.** 

**AI (optional; no call in shipped API):** `OPENAI_API_KEY`,`OPENAI_MODEL`,`ANTHROPIC_API_KEY`,`ANTHROPIC_MODEL`,`OLLAMA_*`,`EMBEDDING_*`,`LANCE_DB_PATH`,`ENABLE_AI_FEATURES`. 

**Other:** `CORS_ORIGINS`(settings), `LOG_*`, `MAX_*`, `RATE_LIMIT_*`(read,**not enforced**), `ENABLE_*`, `DUCKDB`(mem 2GB internal), `TAURI_*`. **No real keys in repo; `.env.example` placeholders only.** Third-party keys = **your own account; no bypassing paywalls/licenses.** 

**Never commit `.env`.** Scanner `.gitleaks.toml`; **not proven run.**

## 9. Usage (primary workflow, honest)

1. Start API + frontend. 2. **Register/login** (`/api/v1/auth`). 3. **Search instrument** `GET /api/v1/instruments?search=...`. 4. **View quote** `GET /api/v1/quotes?symbols=...` (check `is_realtime:false`,`source`,`provider_errors`,nulls). 5. **History** `GET /api/v1/quotes/{figi}/history?start=&end=&interval=1d&adjustment=none`. 6. **Company** `/api/v1/companies`. 7. **Add watchlist** `/api/v1/watchlists`. 8. **Run DCF** `POST /api/v1/valuation/dcf` with explicit `Decimal` inputs (see OpenAPI; `422` invalid). 9. **Check provenance/limitations** in payload + `docs/`. Unavailable ≠ zero; `501` ≠ success. **Not investment advice.**

## 10. Data sources (actual; not real-time; not exchange-authoritative)

- **App-wired:** **`yfinance`** (unofficial, delayed/EOD, no SLA, `is_realtime:false`, **not exchange-authoritative, commercial-use NOT confirmed**); local SQLite/DuckDB seeds (real `instruments` may be **empty**; `adjusted_quotes` `factor=1`,`type=none`; `raw_quotes` empty). 
- **Library adapters (not app-wired; need keys/licenses):** FRED (`FRED_API_KEY`), OpenBB (external; `backends.json`; not started), Alpha Vantage, SEC EDGAR. 
- **NOT available:** real-time/Level-2; licensed **IDX/BEI, OJK, Bank Indonesia, BPS, Kemenkeu**; **corporate-action adjusted series**; reconciliation; total-return series. 
- **Update frequency:** yfinance delayed; DuckDB as-ingested; no freshness guarantee. **Licensing:** unofficial/delayed; **no commercial-use confirmation; no redistribution.** See `docs/data/*`, `DATA_LICENSE_REGISTER.md`. 

## 11. Financial methodology

`docs/finance/FINANCIAL_METHODOLOGY.md`. **`Decimal`, no AI numeric source, no fabrication, missing explicit, invalid rejected.** **DCF FCFF** `Decimal(28)`, `wacc>g`, `EV-net_debt`, no clamp, no double `(1+g)`, no cash double-count, `shares>0`, golden-tested. **BondPricer** day-count canonical, `dv01`,`duration`,`convexity`, no silent-0 yield; `key_rate_duration` `NotImplementedError`; honest curves. **`Portfolio`** reconcile tested. **VaR** documented not app-wired. **No corporate actions; no full bootstrapping; no scenario exec; not all engines wired.** **Not financial advice; not guaranteed accuracy.**

## 12. Testing

```bash
.venv/bin/python -m pytest tests -q -o addopts=''      # expect 69 passed, 0 failed
.venv/bin/python -m pytest tests/unit/test_dcf_correctness.py tests/unit/test_portfolio_ledger.py tests/unit/test_migrations.py -q -o addopts=''
(cd apps/desktop && pnpm typecheck)                    # tsc --noEmit
(cd apps/desktop && pnpm test)                         # currently: no test files
.venv/bin/ruff check apps/api packages tests           # pre-existing lint remains; not gated
```
**Actual here: 69 passed (Python); app 95 routes; `pnpm typecheck` PASS; `pnpm test` no tests; `ruff check .` NOT clean; `mypy strict` NOT clean; `tests/property|contracts|e2e|integration` empty; no security scan gate; no backup-restore test.** No fabricated counts. `docs/testing/VERIFICATION_REPORT.md`. 

## 13. Deployment

**Supported:** local native `uvicorn` + `pnpm dev`; **not** production-hardened; no verified Docker/PG/cloud; `infrastructure/` not wired; **no `PRODUCTION_READY`.** Provide `SECRET_KEY`; HTTPS reverse proxy (no TLS in app); no rate limit; **backup SQLite+DuckDB; restore NOT proven; migrations non-destructive.** `docs/operations/*`. No unlimited-data. 

## 14. Limitations (honest; not exhaustive)

- `PUBLIC_ALPHA`; **not production**; no P0 known but P1 gaps remain. 
- No real-time; delayed unofficial yfinance; `is_realtime=false`. 
- **No corporate-action adjustment in data; `adjusted_quotes factor=1`; adjusted≠guaranteed; no total-return separation; LIM-DATA-004.** `adjustment` param only inverts factor on price if present. 
- No licensed IDX/OJK/BI/BPS; **Indonesia-first not realized in data; no Indonesian accounting/banking.** 
- Real SQLite `instruments` may be empty; no full provenance surfaced; no reconciliation; no freshness/stale API. 
- No PostgreSQL; **no versioned down-migrations; no backup-restore proof; no auto-destructive.** 
- No rate limiting; partial auth; no MFA-login; no revocation; no audit; no encryption-at-rest; no TLS; no scanning gate. 
- No LLM/RAG/citation; `/ai` `501`; AI not source of truth. 
- Many `501`; empty scaffolding packages; `pages/` empty; **no frontend tests; no E2E/property/contract.** 
- Not all financial engines wired; not all golden-tested; no scenario; no full bootstrapping. 
- **Not investment advice; no guaranteed accuracy; no regulatory claim.** 
Full `docs/limitations/KNOWN_LIMITATIONS.md` + `docs/KNOWN_LIMITATIONS.md` + `docs/LAUNCH_AUDIT.md`.

## 15. Roadmap

- **Completed:** honest outputs; startup; `~`; no-fab; honest `501`; real DCF; bond fixes; `schema_version` migrations; cleanup; lean standard; docs. 
- **In progress:** honesty hardening; tests; launch docs. 
- **Planned:** services layer; `SELECT *`; rate-limit; full security/test gate; corporate actions; reconciliation; **licensed IDX; PG-if-measured; screener; wire engines; RAG; autonomous agents; frontend tests; CI green.** `docs/roadmap/IMPLEMENTATION_ROADMAP.md`.

## 16. Contributing

- Inspect repo; **do not invent APIs/data/deps; no placeholder-as-complete; no fabrication; honest `501`.** 
- Small grouped changes; tests for significant changes; run `pytest`,`pnpm typecheck`; **don't weaken assertions to pass.** 
- `docs/standards/LEAN_SCALABLE_ENGINEERING_STANDARD.md`; append migrations (don't edit applied); no auto-destructive. 
- **No secrets in commits.** `.env` ignored. 
- Issues: clear repro; expected vs actual; environment. PRs: describe change+tests+limits. (No `CONTRIBUTING.md` file yet; this section + `docs/`.)

## 17. License

**MIT** (`LICENSE`, copyright 2026 ERIN Engineering Team; `pyproject` `MIT`). No invented other license. 

## 18. Disclaimer

ERIN provides **financial information and research tools**, not guaranteed investment outcomes, **not personalized financial advice**, **not real-time data**, **not exchange-authoritative**, **not regulatory-compliant**, and **no commercial-use data license**. Data may be **delayed, incomplete, unverified, stale, or wrong**; **unavailable ≠ zero**; **do your own verification; consult a licensed financial professional.** Not `PRODUCTION_READY`. No warranty (MIT). 

---

**Status `PUBLIC_ALPHA`.** Honest > impressive. See `docs/LAUNCH_AUDIT.md`, `docs/SECURITY.md`, `docs/RELEASE_CHECKLIST.md`, `docs/KNOWN_LIMITATIONS.md`.
