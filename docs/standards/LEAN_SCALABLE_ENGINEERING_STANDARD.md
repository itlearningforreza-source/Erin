# LEAN SCALABLE SOFTWARE ENGINEERING STANDARD (adopted)

**Standing standard for ERIN.** Source: provided by maintainer (verbatim in chat). Core: **simplest necessary complexity for maximum useful capability**; modular monolith; minimal abstraction; low resources; wide scalability; safe evolution; correctness/security not sacrificed.

## How ERIN complies (verified this session; not overclaimed)

- **Modular monolith**; `apps/api` + `erin.*` namespace; stable interfaces; no premature microservices; no extra infra added.
- **No giant rewrites; small grouped changes; no unrelated edits; no invented APIs/data/deps; no placeholder-as-complete; no fabrication; honest `501`.**
- **Simple data structures; linear-time where possible; no unnecessary sorting/queries/concurrency;** `Decimal`. 
- **DB:** `Decimal`/FK/constraints/`schema_version` + **versioned ordered non-destructive migrations** (`apps/api/src/erin/api/core/migrations.py`, `MIGRATIONS`, `apply_migrations`, `SAVEPOINT`, no auto-destructive, no edit-applied). `alembic` available. 
- **Resource:** no unnecessary background processes; target 8GB; not adding infra.
- **Security baseline:** `SECRET_KEY`; authn/z; parameterized SQL; validation; `.env` not committed; no secrets in logs. (partial; see residuals.)
- **Testing:** unit + added migration tests + regression; **not** full contract/e2e/property/security gate yet. **"Do not claim success without actual verification"** — we report exact counts. 
- **Repo hygiene applied repo-wide:** `ruff --fix` removed **761 unused imports / unused vars / trailing-newline / ordering** (F401/F811/F841/W292, safe only, **not** I001 import-sort which broke a circular import → reverted); tests re-run **69 passed**. 

## Honest conflicts / residuals (not silently ignored)

1. **Database.** Standard says **PostgreSQL/Supabase default when appropriate**. ERIN currently **SQLite + DuckDB**, local-first, EXPERIMENTAL, no measured bottleneck. **Decision honoring §12:** **do NOT migrate to PG now**; add migrations first; migrate **only on measured need** (multi-writer/concurrency, >1 app instance, data > disk, `check_same_thread`, SQLite WAL limits) with tested migration + restore + perf. (updates ADR-002.)
2. **`schema_version` + migrations added;** baseline wraps existing idempotent `CREATE TABLE IF NOT EXISTS`; **no auto-down-migration; no production auto-destructive; existing applied not rewritten.** 
3. **`services/` + `middleware/` not yet populated;** some logic in routers; not a full repository pattern. **Pragmatic, not over-layered** (lean), but a gap vs §1. 
4. **`SELECT *`** in parts; keyset pagination; `LIKE` escaping; nested `sqlite_transaction`; **not fully removed** (careful, not over-optimizing). 
5. **Scalability knobs not enforced** (`MAX_*`,`RATE_LIMIT`,DuckDB mem, cache, streaming); scale only on measured bottleneck (§6/§12). 
6. **Testing gate not fully green:** `properties/contracts/e2e/integration` empty; migration test added; **mypy/ruff full clean not achieved; bandit/pip-audit/semgrep/gitleaks not gated; frontend tests none.** 
7. **Empty scaffolding packages** not removed (no code inside; backed up; `packages/*` workspace) — safe but present; not claimed implemented. **Lean says remove if unused**; left for explicit cleanup to avoid touching shared workspace. 
8. **No PostgreSQL/Supabase; no Supabase CLI;** §5 DB automation **N/A unless PG adopted.**
9. **UI:** minimalist direction; **no proprietary Apple copying;** current UI not fully re-audited; `pages/` empty; no fake data (post-fix); **not all dead controls removed** (many `501` honest). 
10. **Docs** partly contradictory historically; ADR-002/003 corrected; not every root doc rewritten. 

## "Smallest necessary complexity" checklist applied

Simple modules; one DB; minimal infra; stable interfaces; **no added complexity without measured need**; **migrations before any DB switch**; verify with tests; honest reporting. **No `PRODUCTION_READY`.**
