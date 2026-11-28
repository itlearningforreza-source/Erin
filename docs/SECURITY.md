# Security

**Honest baseline. No regulatory compliance claim. `PUBLIC_ALPHA`.** Full threat `docs/security/THREAT_MODEL.md`. Root `SECURITY_THREAT_MODEL.md`/`SECURITY_ASSESSMENT.md` partial. 

## Practical security baseline (implemented; verified in source)

- **Secrets:** `SECRET_KEY` no hardcoded default; ephemeral non-prod; **production fail-fast** if unset/short/known-bad; `.env` **gitignored + untracked**; `.env.example` placeholders only; **no secrets printed/committed**; `.gitleaks.toml`. (Local `.env` may contain real keys; not committed.) 
- **AuthN:** OAuth2 bearer; bcrypt; JWT; **`type=access`**; `is_active`; `SECRET_KEY`. 
- **AuthZ:** roles; **`ADMIN` exact `json.loads`**; **anti-IDOR `remove_position`**; per-user tool calls. 
- **Input validation:** pydantic v2; `422`; `Decimal`; safe `metadata json`; **SQL parameterized `?`**; no `exec`/`eval`; **no `_execute_python`.** 
- **Provider safety:** honest; no silent error; SSRF guard in `market_intel.ai.tools` (**not app-wired**); no bypass paywalls/licenses. 
- **`~` path safe**; no shadow DB. 
- **No secrets in logs**; no stack traces to public? FastAPI default `500`; `HTTPException` honest messages. 

## Residual risks (not resolved; honest)

- **In-process `RateLimitMiddleware` added** (`RATE_LIMIT_*`, `429`); **not a distributed gateway; multi-replica needs gateway.** 
- **No lockout; no MFA-on-login verify; no token revocation / `token_version` use; no session store; no refresh hardening.** 
- **No full audit log; no observability/metrics; no security test suite.** 
- **`schema_version`/migrations no restore proof; no encryption at rest; no TLS in app** (use reverse proxy + HTTPS). `0.0.0.0`. 
- **`_query_database` now table-allowlisted; not app-wired; don't expose.** 
- **`LIKE %..%` no escaping; nested `sqlite_transaction`; shared conn `check_same_thread=False`.** 
- **No `pip-audit`/`bandit`/`semgrep`/`gitleaks`/`mypy`/`ruff` clean gate; CI `ci.yml` not proven green.** 
- **AI/untrusted docs:** no LLM app-wired; **must not** expose `_query_database`/`_http_request`/`_execute_python`; no sandboxed tool allowlist. 
- **No multi-tenant proof. No regulatory/enterprise claim.** 
- **No DB `schema_version` restore.** Backup before production. 

## Recommended before public production (not done)

Lockout; MFA; revocation; `token_version`; full audit; scanning gate; TLS; encryption-at-rest; secrets vault; sandboxed tools; **distributed rate-limit; restore production; `pip-audit`/`bandit`/`semgrep`/`gitleaks`.** (rate-limit + `_query_database` allowlist + SQLite restore test added; not complete.) 

## Reporting vulnerabilities

Open a **private** GitHub security advisory / contact maintainer; **do not** post secrets. No `SECURITY.md`-formal disclosure SLA; not claimed. 
