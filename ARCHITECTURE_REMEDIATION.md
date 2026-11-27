# ARCHITECTURE_REMEDIATION.md

## Baseline
- Single **FastAPI `erin.api.main:app`** (apps/api) + a **duplicate `erin.market_intel.api.main:app`** (`erin.api_entry`). `portfolio.py`+`portfolios.py`. `erin` PEP420 namespace across `packages/*/src` + `apps/api/src` not all installed. 
- Target (Part 2): **resource-efficient modular monolith**, 12 bounded contexts, no K8s/Kafka/Redis-Cluster/ClickHouse for local. Currently **12 contexts not separate; 8 empty shells.** 

## Remediation (this pass + recommendations)
### Applied (verified)
1. **API routing:** remove duplicate router prefixes; single `/api/v1/...`; 94 routes; no `/api/v1/X/api/v1/X`. `admin` no longer `/api/v1/admin/api/v1/admin`. 
2. **Config:** `model_validator`, no insecure `SECRET_KEY`, `secrets`, production fail-fast; recommend `model_config=SettingsConfigDict`. 
3. **`erin.data_core` correctness:** `Url`, `SourceConfiguration`, `sources` INSERT/UPDATE bindings. 
4. **`ai_intelligence`:** `field`, dataclass ordering, `@dataclass`, `_check_system_task_dependencies`, `result_callback` wiring, retry `base_delay*factor^(n-1)`, `tasks_failed`. 
5. **`orders` honest.** 
6. **Frontend:** dangling `ChartPanel`, fabricated `NewsPanel`. 
7. **Packaging tests:** `tests/conftest.py`. 
### Recommended (not applied; not a rewrite)
- **Remove `erin.market_intel.api` + `api_entry` + `portfolio.py` + `market-intel.security` duplicate**; serve one app. 
- **`uv` workspace + `uv sync`**; install `erin-*`; no hardcoded paths; `model_config`; `pytest-asyncio`. 
- Keep SQLite+DuckDB+Parquet+LanceDB local; Postgres server profile; **no K8s/Kafka/Postgres/Timescale/ClickHouse requirement for local**; remove unused heavy deps + unused workspace.dependencies; **no `Dockerfile`→add minimal**; no Redis required local. 
- In-process typed interfaces; async jobs only where needed; `Domain events`/`Transaction boundaries` incremental. 
- **ARCHITECTURE/Part 2 bounded contexts** populate `quant_finance/...` or **document they are `market_intel` submodules**; not claim implemented. 
- **Migrations** Alembic; no destructive. 

## Architecture vs actual (contradictions)
README `PRODUCTION-READY`; ADR014 K8s/Kafka; ADR015 Kafka app not wired; `DATABASE_SCHEMA` missing `.sql`; CI artifacts; `commit_msg.txt`; HEAD "dual fixed" but dual remains; `DOMAIN_MODEL` bounded vs empty; `IMPLEMENTATION_STATUS`... → **README honesty applied; rest documented.** 

## Deployment profiles
Local workstation (SQLite+DuckDB, no K8s/Kafka/Redis required; minimal 8GB); single-server; multi-user (Postgres+Redis+auth+RBAC hardening); enterprise (mTLS/OIDC/RBAC/audit/backup/SBOM/independent review) — **enterprise not implemented.** `RESOURCE_POLICY` 50GB budget; check disk; `minimal` default; no `Dockerfile`. 

## Not a Bloomberg rewrite. Not regulatory compliant. 
