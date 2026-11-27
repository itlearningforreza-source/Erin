# DEPLOYMENT_GUIDE.md

**Honest. NOT production-ready. No `Dockerfile`. No verified deployment. No regulatory compliance.** Local development evidence only. See `RESOURCE_POLICY`, `KNOWN_LIMITATIONS`, `SECURITY_ASSESSMENT`, `infrastructure/`.

## Local workstation (8 GB RAM, 256 GB SSD, i3, Fedora; no K8s/Kafka/Redis-Cluster/ClickHouse)
1. **Python 3.12** (`.venv`, `uv sync` recommended; **`uv` workspace + install `erin-*`**; do NOT rely on system 3.14; currently `erin.market_intel` not installed → use `uv sync` or `PYTHONPATH=packages/*/src`). 
2. **`SECRET_KEY`** strong random ≥32 in env/`.env` (**never** `your-super-secret-key-change-in-production-min-32-chars`); `APP_ENV`, `DEBUG=false` for any non-local; `SQLITE_PATH`,`DUCKDB_PATH`,`PARQUET_DIR`,`LANCE_DB_PATH`. `.env` **not** committed; `.env.example`. 
3. `python -m erin.api.main` / `uvicorn erin.api.main:app --host 127.0.0.1 --port 8000` (served app). **Do NOT use `erin.market_intel.api.main` / `erin.api_entry` (mock scaffold).** `init_db`. `scripts/seed_database.py`, `scripts/initialize_providers.py`, `scripts/start_ingestion.py` (currently hardcoded `/home/rezaahmadkhairuddin/ERIN` — **fix paths before use**). 
4. Frontend `apps/desktop`: `pnpm` (CI currently `npm ci` inconsistency); `pnpm install`; `pnpm tauri dev` / `pnpm dev` + Vite `1420`, backend `8000`, `/api` proxy; **Vite alias `apps/packages`→`packages` fix; `@erin/ui-core` empty; `ChartPanel` removed; no frontend tests.** Tauri `src-tauri`. 
5. SQLite (WAL) + DuckDB + Parquet; `scripts/seed_database.py`. No Postgres/Redis required. 

## Broken deployment items (not silently fixed)
- **No `Dockerfile`** (CI `docker build`, `build-push-action`, hadolint, Trivy image, k8s image reference `erin/market-data-api:1.0.0`, GHCR... **fail**). Add minimal. 
- `docker-compose.yml` only Redis; commented Postgres; no app service; CI `docker-compose up -d redis`. 
- **CI `.github/workflows/{ci.yml,ci-cd.yaml}` broken** (`scripts.ecp.release_gate` absent, `models/`, `packages/market-intel/tests`, `requirements.txt`, `biome`, `npm ci` no lock, `docker build`, `pytest tests/property` empty→exit5, `pytest models -m verification`, `pytest packages/market-intel/tests`, `cargo test`, `pnpm biome`, `docker-compose`, `deploy-staging needs self`, `duplicate runs-on`, `pytest-asyncio` was pinned 0.23.3→**fixed 0.24.0**, `PYTHONPATH`...). `ci-cd` Node20 vs 22. `npm` vs `pnpm`. **Not production pipeline.** 
- **Kubernetes/Helm/Terraform/ArgoCD** in `infrastructure/` committed but **not applied/verified; `kustomization` missing patches/config; `secrets.yaml` placeholder `changeme`; no `Application`; `market-data-api` no such app; Kafka/Postgres/Timescale not wired.** 
- **No migrations** (Alembic installed, no `alembic/`; inline `CREATE TABLE IF NOT EXISTS`; `MigrationManager` not applied; `DATABASE_SCHEMA` missing `.sql`). No backup/restore verified. 
- No TLS/auth-hardened production; `DEBUG`; `SECRET_KEY`... (app hardened; not deployment). No `LICENSE_HEADER`. 

## Production (NOT ready)
Requires: fix CI; `Dockerfile`; `uv sync`; `SECRET_KEY`; `model_config`; hardened auth (MFA/lockout/revocation/RBAC/`is_active`/no-IDOR/rate-limit/SSRF/prompt-injection/no `_execute_python`); `market_intel.api` removal; real licensed providers; `Docker`/`k8s` applied + secrets; Postgres; backups; observability; **independent security + model validation; no regulatory claims.** 

## Resource profiles
See `RESOURCE_BENCHMARK.md`. `minimal` default. ~91 MB import; `.venv`6.5G `target`21G. 

## Not claiming production readiness, compliance, or verified deploy. 
