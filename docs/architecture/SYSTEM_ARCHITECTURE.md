# System Architecture (actual, not aspirational)

**Status:** local-first **single-process modular monolith**. See `docs/audit/BASELINE_AUDIT.md` for evidence. Aspirational distributed designs in root docs / `infrastructure/` are **not** the running architecture.

## Components

```
Desktop (Tauri2 + React18 + Vite)  apps/desktop
        │  HTTP /api/v1  (VITE_API_BASE_URL)
        ▼
FastAPI app  apps/api  (erin.api.main:app)  ── auth, routers
        │
        ├─ erin.api.core.database → SQLite (txnal/metadata)  + DuckDB (analytics)
        ├─ raw SQL (sqlite3) + (sqlalchemy dep, not on hot path)
        └─ erin.* domain packages (namespace):
             erin.market_intel  (valuation, risk, fixed_income, quant, portfolio, adapters, ai, macro, derivatives, ...)
             erin.data_core     (source_registry, integrity, document_pipeline, connectors, discovery)
             erin.data_infra    (ingestion, quality, storage)
             erin.ai_intelligence (agent framework)
             erin.core          (config/exceptions/logging inside market-intel)
```

## Runtime boundaries

- **apps/api** is the only networked service. `middleware/` has `RateLimitMiddleware`; `services/` empty; routers contain logic.
- **`apps/desktop`** pure client; no business logic in Rust; Tauri shell only. No `pages/`.
- **Domain packages** are libraries; **only `erin.market_intel.valuation.engine.DCFEngine` is currently wired** (`POST /api/v1/valuation/dcf`). Others are independently usable + tested but not exposed via `apps/api`. `apps.api` now depends on `erin-market_intel` (+ `erin-data-core`, `erin-data-infra`, `erin-ai-intelligence` installed; `tests/conftest` adds src roots regardless).
- **Data providers** live in `erin.market_intel.adapters` + `erin.data_core.connectors`, **but `apps/api` calls `yfinance` directly**; no live IDX feed; external **OpenBB** optional separate process (`backends.json`, not started).
- **AI** has no LLM call in shipped API; `erin.ai_intelligence` + `market_intel.ai` are not app-wired. **AI never overrides deterministic calcs.**
- **Rust** Tauri shell; no domain logic. `infrastructure/` k8s/helm/terraform not wired. **Redis** in `docker-compose` not used by app. **No PostgreSQL/ClickHouse/Kafka.**

## Storage

- **SQLite** `~/.erin/data/erin.db` WAL FK; `CREATE TABLE IF NOT EXISTS` baseline + **versioned `schema_version` migrations**; path `expanduser+resolve`. `sqlite_transaction` = fresh conn + autocommit. `sqlite_transaction` + `get_sqlite_db` coexist.
- **DuckDB** `~/.erin/data/erin_analytics.duckdb`; `memory_limit=2GB`,`threads=4`; `INSTALL` offline-safe; tables `raw_quotes`,`normalized_quotes`,`adjusted_quotes`,`macro_observations`,…; `~` resolved.
- Parquet dir; LanceDB shim (unused by app); no 50GB quota enforcement; no retention/backup automation.

## Request flow

`get_current_user` → router → `sqlite_transaction`/`get_sqlite_db`/`get_duckdb_db` → response model. Honest `501` where unimplemented; `422` invalid; `null`/`source:"unavailable"`/`warnings` for missing data; **no fabrication**. Financial outputs **decimal-string** where new (`POST /dcf`).

## Cross-cutting

- Config `erin.api.core.config.Settings` (+`.env`); `SECRET_KEY` hardened.
- Rate-limit `429`; no full audit; no metrics; `/health` readiness + `/health/live`. `MAX_*` read not enforced.
