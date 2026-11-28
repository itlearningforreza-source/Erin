# Threat Model (actual state + residual)

**Framework:** STRIDE + financial. **Scope:** `apps/desktop` + `apps/api` + `erin.*`. **Not** a compliance claim. Root `SECURITY_THREAT_MODEL.md` (DRAFT, broader) not fully proven; `SECURITY_ASSESSMENT.md` + `KNOWN_LIMITATIONS` partial. **No security test suite here.**

## Trust boundaries

User/desktop ↔ FastAPI; FastAPI ↔ SQLite/DuckDB (local files); FastAPI ↔ external providers (yfinance/OpenBB/FRED…); apps/api ↔ (not-wired) LLM/tools; local `.env` secrets. **Data from providers/docs is untrusted.**

## Implemented controls (verified in source)

- **AuthN:** OAuth2 bearer; bcrypt; JWT `SECRET_KEY`; **`type=access`**; `is_active`; password policy. **No hardcoded SECRET_KEY; ephemeral non-prod; prod fail-fast; known-bad rejected.** `.env` gitignored.
- **AuthZ:** roles; **`ADMIN` exact `json.loads`**; **anti-IDOR `remove_position`**; per-user `tool_calls`. (partial; no multi-tenant proof.)
- **SQL:** **parameterized `?`**; read-only `_query_database` SELECT-only+filters (not app-wired). `metadata` JSON parsed. 
- **Secrets:** not printed; not committed. `.gitleaks.toml`. **No proof `gitleaks` ran.** local `.env` has real keys. 
- **`~` path safety** (no shadow DB); **DuckDB offline**; no `exec`/`eval`; **no `_execute_python`**; `market_intel.ai.tools` SSRF+SSRF allowlist (not app-wired); no `_http_request` to internal. 
- **No fabrication**; no silent errors; honest `501`. 
- **CORS** explicit origins. 

## Residual risks / NOT implemented

- **No rate limiting** (`RATE_LIMIT_*` unused); **no lockout; no MFA-on-login verify; no token revocation/`token_version` use; no refresh hardening; no session store.** 
- **`_query_database` can `SELECT users`** (not app-wired; no table allowlist). 
- **`LIKE` user search no escaping.** `sqlite` conn shared `check_same_thread=False`. 
- **No audit comprehensiveness; no metrics; no `pip-audit`/`bandit`/`semgrep` gate; no dependency scanning proof.** 
- **No TLS in app** (dev localhost; needs reverse proxy). **`0.0.0.0` APP_HOST.** 
- **Untrusted AI docs / prompt injection:** no LLM/tool exec app-wired **but must keep so; `_query_database`/`_http_request` dangerous if ever exposed; no sandbox.** 
- **No encryption at rest;** SQLite/DuckDB plaintext. **No backup-restore test.** 
- **No regulatory compliance.**

## STRIDE sketch

Spoofing→auth; Tampering→parameterized SQL+FK+`SECRET_KEY`; Repudiation→(partial audit); Info disclosure→secrets+IDOR+no-fab+no rate-limit; DoS→no limits+DuckDB mem; EoP→RBAC+anti-IDOR+no exec+SSRF. 

**Recommendation Phase 10:** rate-limit, lockout, revocation, audit, scanning gate, TLS, encryption-at-rest, sandboxed tools allowlist, table allowlist, security tests.
