# Production Readiness — execution of `.opencode/plan/PRODUCTION_READY_PLAN.md`

**Status remains `PUBLIC_ALPHA`, NOT `PRODUCTION_READY`.** We executed the **highest-priority verifiable subset** of the plan; honest; no fabricated production claim. Target chosen **A. Production local single-user**. Branch `production-readiness`.

## Release target
**A** (local single-user; SQLite/DuckDB; delayed `yfinance` clearly labeled). Not B (multi-user hosted/PG) not C (institutional). 

## Implemented this execution

### Phase 0 — baseline
- baseline re-confirmed **69→75 passed**; no known P0; backup `~/.erin-backup-*`; branch; no P0-freeze violation. 

### Phase 1 — clean-room (partial, honest)
- **P0 found & fixed:** `apps/api` declared `erin-market_intel`, but **no `tool.uv.sources`** → `uv pip install -e apps/api` failed `erin-market-intel missing tool.uv.sources`. **Fixed** `[tool.uv.sources] erin-market-intel=workspace...`. 
- Clean-room test. **`uv sync`+`uv pip install -e...` documented.** 
- **PROVEN clean-room:** fresh `/home/.../erin-cleanroom` venv; `uv pip install -e . -e apps/api -e packages/{market-intel,data-core,data-infra,ai-intelligence} fredapi` → **283 packages**; `from erin.api.main import app` **96 routes**; **`pytest` 75 passed.** 
- **Honest finding:** **full fresh install pulls huge `torch`+`transformers`+`sentence-transformers`+`nvidia-cudnn`/`nvidia-*` (CUDA) + `quantlib`+`arch`+`cvxpy`+`lancedb` + LLM SDKs...** though **shipped `apps/api` never calls them.** Conflicts **LEAN low-resource.** It can hit **disk quota** on a small `/tmp` tmpfs (observed); works on `/home`. **Recommendation:** split optional extras (`ai`,`quant`,`data-vector`) so production-local doesn't require torch/CUDA. **Not implemented in this session.** 
- `tests/conftest` makes `pytest` work regardless of install; but app runtime needs `erin-market_intel`.
- `.env.example`,`SECRET_KEY`,`~` safe, `schema_version`, restart, `/health`. 

### Phase 6 — security hardening (concrete)
- **`middleware/` implemented.** **`RateLimitMiddleware`** in-process fixed-window per client+path; `RATE_LIMIT_DEFAULT/BURST/HEAVY`; **`429`+`Retry-After`**; exempt `/health`,`/health/live`,docs; bounded memory; **not a distributed gateway**; **no infinite retry.** `app.add_middleware`. **(tested.)** 
- **`_query_database` (market_intel.ai.tools, not app-wired)**: **table allowlist** (`ALLOWED_TABLES`); reject `users/roles/tool_calls/schema_version/sqlite_*`; still read-only single-SELECT + no UNION + no multi-statement; **honest rejection.** **(not exposed in apps/api; don't expose.)** 
- Existing `SECRET_KEY`, `type=access`,`is_active`,`ADMIN`,anti-IDOR, parameterized, no `_execute_python`, SSRF. 
- **Remaining P1 security:** lockout, MFA-login, token revocation/`token_version`, session store, refresh hardening, full audit, **TLS**, **encryption-at-rest**, secrets vault, **scanning gate**, tenancy. **No `PRODUCTION_READY`.**

### Phase 7 — durability + restore proof (concrete)
- `apps/api/.../core/backup.py`: **`backup_sqlite`** (`sqlite3.backup`), **`restore_sqlite`** (`PRAGMA integrity_check`, **refuses overwrite unless `allow_overwrite=True`**, **never deletes original**), `schema_version`, `~` expand. 
- **`tests/unit/test_backup_restore.py` (3)**: roundtrip + `schema_version` + no-overwrite + integrity + source-missing. **Restore proven for SQLite.** 
- Existing `schema_version` + ordered non-destructive migrations. **Not** full DuckDB restore, not PG PITR, not restore-on-production. **Backup rotation not automated.**

### Phase 9 — reliability + health (concrete)
- **`GET /health` readiness**: app + **SQLite `SELECT 1`** + `schema_version` + `status` healthy/degraded + `checks` + honest note; `GET /health/live`. No secrets/stack. **(tested.)** 
- No global error envelope rewrite; no observability metrics; `MAX_*`/`RATE_LIMIT` now rate-limit enforced but `MAX_MEMORY_MB/CPU`/jobs not. 

## What remains NOT done (honest; blocks `PRODUCTION_READY`)
See `.opencode/plan/...` + `docs/RELEASE_CHECKLIST.md`. Especially: **clean-room full reinstall + lightweight extras; no CI-green; `ruff`/`mypy` not clean; no frontend/E2E/property/contract; `pnpm build`/`tauri` not proven; corporate actions; adjusted data; reconciliation; provenance full; no licensed IDX; not Indonesian-production; no `PRODUCTION_READY`.** Not claiming.

## Final status
**`PUBLIC_ALPHA`.** Not `PUBLIC_BETA`/`RELEASE_CANDIDATE`/`PRODUCTION_READY`. **No known P0; P1 partial.** 75 tests passed. 
