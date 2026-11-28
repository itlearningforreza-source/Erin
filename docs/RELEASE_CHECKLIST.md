# Release Checklist

**Status `PUBLIC_ALPHA`. Do not publish `PRODUCTION_READY`. No P0. P1 hardening partial.** Verify actual; no fabricated.

## Installation
- [ ] `uv sync` + `uv pip install -e . -e apps/api -e packages/{market-intel,data-core,data-infra,ai-intelligence} fredapi`
- [ ] `.env` from `.env.example`; `SECRET_KEY` set strong; **not committed**; `.env` gitignored
- [ ] `pnpm install --frozen-lockfile`
- [ ] (fresh-clone clean-room reinstall **not fully proven** here)

## Startup
- [x] `uvicorn erin.api.main:app`; app import; **95 routes**
- [x] `init_db` idempotent; `schema_version`; no auto-destructive
- [x] `GET /health`
- [x] `pnpm typecheck`
- [ ] `pnpm dev`/`tauri` not fully proven; `pnpm test` no tests
- [ ] shutdown/restart; no corruption (WAL; not PG; not multi-writer-proof)

## Core workflow
- [x] auth; instruments; quotes (honest); history; company; watchlist; portfolio; **`POST /dcf`**
- [x] no fabrication; honest `501`; `null`/`source`; `is_realtime=false`
- [ ] no unresolved P0

## Data providers
- [x] `yfinance` delayed honest; provider errors
- [x] not real-time; not exchange-authoritative; `is_realtime=false`
- [ ] **no corporate-action adjusted data; no reconciliation; no licensed IDX; commercial-use not confirmed**
- [ ] stale data not flagged; provenance partial

## Financial calculations
- [x] DCF golden; portfolio ledger; bond fixes; invalid reject; `Decimal`
- [ ] not all engines wired/golden; ratio not verified; `float` VaR; no scenario

## Security
- [x] `SECRET_KEY`; `.env`; `type=access`;`is_active`;`ADMIN`;anti-IDOR; parameterized; no `_execute_python`
- [ ] no rate-limit; no full scan; no restore; no TLS; no encryption-at-rest

## Quality
- [x] **69 passed** Python; `pnpm typecheck`; no fabricated
- [ ] `ruff check .`/`mypy`/CI **not green**; `tests/{property,contracts,e2e,integration}` empty; **no frontend tests**; no E2E; no migration restore; no backup restore; no security gate; `PUBLIC_ALPHA` not `PRODUCTION_READY`

## Documentation
- [x] README rebuilt honest; architecture/data/finance/security/ops/limitations; `LAUNCH_AUDIT`
- [x] `CHANGELOG`, `docs/KNOWN_LIMITATIONS`, `docs/SECURITY`, `docs/RELEASE_CHECKLIST`
- [x] MIT `LICENSE`
- [x] `.env.example`; no secrets
- [ ] some root docs contradictory; not everything rewritten

## Release
- [ ] **NOT** auto v1.0; recommend **`0.x` `PUBLIC_ALPHA`**; tag `v0.x-alpha`; no `PRODUCTION_READY`
- [ ] **Block release if P0**; P1 must be explicitly disclosed
- [ ] backup; **restore test**; rollback; no destructive migration
