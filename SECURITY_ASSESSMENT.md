# SECURITY_ASSESSMENT.md

**Honest. No SOX/SOC2/GDPR/MiFID II/SEC 17a-4/Zero-Trust compliance claims. No independent security review. Not production security.** No secrets printed; `.env` local + ignored; no secrets in git. 

## What exists (apps/api `erin.api.main`)
- JWT (**HS256**, `SECRET_KEY`, 15min access + 30d refresh, `oauth2_scheme`, `get_current_user`, `get_current_active_user`), `passlib` **argon2**, `register` (public `VIEWER`), `login`, `refresh`, `logout`, `password/change`, **`mfa/setup`,`mfa/verify` (`pyotp`)**, admin `users`+`roles`, `audit_events`, `jwt`, `secrets`, `secrets.token_urlsafe`. 
- `CORSMiddleware(allow_credentials=True, allow_methods=["*"],allow_headers=["*"], allow_origins=CORS_ORIGINS localhost)`. `Settings` `DEBUG/APP_DEBUG=true`,`APP_HOST=0.0.0.0`, `extra=allow`, provider keys, `PASSWORD_*`,`RATE_LIMIT_*`(unused), `REDIS_URL`. `security` separate in `market-intel`. 
- `pydantic` validation; parameterized SQL; `.gitleaks.toml`, `pre-commit`, `bandit/semgrep`, `.env` ignored. `Tauri`. 

## Applied in this pass
- **`SECRET_KEY` no insecure default; production `ValueError`; ≥32 prod; reject known insecure; ephemeral random non-prod; `model_validator`.** Local `.env` key rotated (not printed; untracked). `os.getenv`+`.env` subtlety fixed via no-default + pydantic-settings. 
- **No order placement / no fabricated `orders`.** 
- **No fabricated frontend news.** `tsc`. 
- `.gitignore` `!.env.example`. 
- (cont.) pydantic v2 `model_config` + `protected_namespaces=()`. 
- (cont.) `create_access_token type=access` + `get_current_user` **requires `type=="access"`** (rejects refresh-as-access) + enforces `is_active`. 
- (cont.) `admin` `_has_admin` `json.loads` **exact `ADMIN`, no substring**. 
- (cont.) `portfolios.remove_position` ownership check (anti-IDOR). 
- (cont.) `model_config` (was deprecated `class Config`). 
- (cont.) no fabricated `FRED` macro calendar events. 

## Findings (NOT resolved; honest)
- **No secrets committed** but `.gitignore`/`.gitattributes`/`.env.example` were untracked; `.env.example` was ignored by `.env.*` (fixed); `SECRET_KEY` was insecure (fixed); provider keys are user's responsibility; **rotate any key ever in `.env`**; don't commit. 
- **MFA not verified on login**; no `totp.verify` on `login`. **No account lockout.** (refresh-as-access **fixed**: `type=access` required; `is_active` **enforced in `get_current_user`**.) **No revocation/token_version; `logout` no-op; no `iss/aud`.** **`PASSWORD_MIN_LENGTH`/`PASSWORD_REQUIRE_*` not enforced on `register`; no login throttle.** 
- **RBAC:** `admin` (substring **fixed**: `json.loads` exact `ADMIN`); roles seeded; no global RBAC everywhere; `get_current_user`. 
- **Authorization:** `market_data`,`instruments`,`companies`,`fixed_income`,`derivatives`,`data_health`,`valuation GET /models`,`risk GET /var/models/results`,`admin`... **no global auth**; `watchlists`/`portfolios`/`workspace`... `user_id`; **`portfolios.remove_position` IDOR (fixed: ownership check)**; `risk` results not scoped; `market_intel.api` no auth. 
- **`market_intel/security/*` not wired; `hardening` placeholder SKIPPED; `penetration NotImplemented`.** 
- **Rate limiting absent**; `RATE_LIMIT_*` unused; no security headers; no CSRF (bearer); docs exposed; `allow_credentials`+`*`. 
- **SSRF:** `data-core` connectors + `_http_request` arbitrary; no allowlist/private-IP; no `url` scheme; `_fetch_ojk/_fetch_generic`. 
- **`market_intel.ai.tools` `_execute_python` removed; no `subprocess`/`os.environ`; no synthetic; `_query_database` read-only `SELECT` + no injection + safe `LIMIT`; `_http_request` SSRF-blocked (scheme + private/metadata IP); `_store_audit` raw; `allowed_roles`/`sandbox_profile`/`ApprovalManager` not enforced; `apps/api /ai/tools/execute` no-op currently.** 
- **Prompt injection no defense;** `rag._build_prompt` raw; `_mock_generate`; `macro` scraping; retrieved docs must not override system. 
- **Safe file processing** `_parse_excel`... `document_pipeline`, `openpyxl`, `beautifulsoup4`, `bleach`, `nbconvert`...; sandboxed execution not for app; `tauri-plugin-fs/shell/http`; `tauri` CSP...; no verified. 
- **Encryption at rest / TLS in transit** not enforced; SQLite plain; `.env` 600; `k8s secrets placeholder`; `mTLS` not app. 
- **Audit logs** `audit_events` + `_store_audit` but raw + incomplete; no immutable. **Backup/restore** `market-intel deployment backup` + k8s... not verified; **no `Dockerfile`; no SBOM run; `pip-audit||true`.** 
- `class Config`→`model_config`; `DEBUG` default true. `api_host 0.0.0.0`. 

## Not claiming
SOX/SOC2/GDPR/MiFIDII/SEC17a-4; compliance; independent review; pentest; encryption; mTLS; ZeroTrust. Need qualified independent review. 
