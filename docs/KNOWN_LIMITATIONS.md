# Known Limitations (public)

See canonical `docs/limitations/KNOWN_LIMITATIONS.md`. **`PUBLIC_ALPHA`, not production.** No fabrication. Unavailable ≠ zero. Not investment advice.

- **No real-time; delayed unofficial `yfinance`; `is_realtime=false`; not exchange-authoritative; no SLA; commercial-use not confirmed.** 
- **No corporate-action adjustment in data; `adjusted_quotes factor=1`,`type=none`; adjusted≠guaranteed; no total-return separation; `adjustment` only inverts factor on price; `key_rate_duration` not implemented; no full curve bootstrapping; LIM-DATA-004.** 
- **No licensed IDX/BEI/OJK/BI/BPS; no real-time IDX; no Indonesian accounting/banking; Indonesia-first not realized in data.** 
- Real SQLite `instruments` may be empty; no full provenance surfaced; no reconciliation; no freshness/stale; no license runtime; no revision history. 
- No PostgreSQL; SQLite+DuckDB; **`schema_version` + ordered non-destructive migrations; no down-migration; no restore proof; no auto-destructive.** 
- **In-process rate-limit added;** partial auth; no MFA-login; no revocation; no full audit; no TLS; no encryption-at-rest; no security gate; no `PRODUCTION_READY`. 
- No LLM/RAG/citation; `/api/v1/ai/*` `501`; AI not source of truth; `erin.ai_intelligence` experimental. 
- Many `501`; empty scaffolding packages; `apps/desktop pages/` empty; `services/`/`middleware/` empty; **no frontend tests; `tests/{property,contracts,e2e,integration}` empty; `ruff check .`/`mypy` not clean; CI not proven green.** 
- Not all financial engines app-wired; not all golden-tested; no scenario; `VaR` `float`; ratio not verified; no `POST /valuation/runs`; no `/risk/var/calculate`; no `/ai`; `/fixed-income/.../analytics` `501`. 
- Not investment advice; no guaranteed accuracy; no regulatory/enterprise claim. 
