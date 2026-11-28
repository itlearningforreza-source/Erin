# Known Limitations (actual; honest)

**Status EXPERIMENTAL/ALPHA.** Root `KNOWN_LIMITATIONS.md` is broader and partly contradictory (e.g. `_execute_python`, `PG/Kafka/ClickHouse`, `type=access applied` + not applied). This doc reflects code.

## Data

- No licensed/official IDX/BEI/OJK/BI/BPS/Kemenkeu feed; **Indonesia-first not realized in data.** 
- **yfinance only** app-wired; unofficial, delayed, no SLA, not exchange-authoritative, **`is_realtime:false`.** Real-time/Level-2 **NOT.**
- **Real SQLite `instruments` count = 0**; DuckDB `adjusted_quotes` 1500 `factor=1`,`type=none`; `raw_quotes` empty; shipped shadow `~` DB separate (pre-existing, backed up, not used after fix).
- **No corporate actions; `adjusted_quotes` not truly adjusted; no total-return vs price-return separation; LIM-DATA-004.**
- No reconciliation; no full provenance; no license runtime; no freshness/stale API; no revision history. **No fabrication post-fix.**

## Financial

- DCF FCFF tested; **not multi-stage WACC/stub/mid-year/ΔNWC timing; not FCFE-full/Residual-Income; not scenario; no currency-mixing check; `cash` unused in EV; `net_debt` caller-set.**
- **Ratio engine not golden-tested; not API.** No Indonesian banking. 
- **Bond:** not full ISDA day-count; no bootstrapping; no holiday calendar; `ACT/ACT`→365.25; **`key_rate_duration` NOT; analytics API `501`; no seeded bonds.** `key_rate_duration` raises. 
- **`PrecedentTransactions`/SOTP/DDM-H not fully tested.** `VaR.to_dict` `float`. 
- **VaR/Stress not app-wired; `/risk/var/calculate` `501`; no live returns.** No credit risk. No single VaR captures all. 
- **Backtest not verified; no look-ahead/survivorship proof; corporate actions absent; cost model not proven; LIM-FM-*.** 
- **Corporate actions NOT_IMPLEMENTED.** 
- `Decimal` used; **not all rounding policy defined; `float` in VaR; `datetime.utcnow`.**

## API / UX

- Many `501`: `/valuation/runs`,`/valuation/models*`,`/risk/var/calculate`,`/risk/stress-tests`,`/fixed-income/bonds/{figi}/analytics`,`/fixed-income/curves/{id}/interpolate`,`/derivatives/*`,`/workspace` POST,`/ai/*`,`/validation*`. `POST /valuation/runs` honest 501; **`POST /valuation/dcf` real.** 
- `GET /valuation/models` `[]`; no model store. `/quotes/ws/quotes` no streaming. `/health` trivial. 
- **No rate limiting; partial auth hardening; no token revocation; no MFA-login; no audit full.** 
- **No real-time; no `pages/`; no frontend tests; `501` controls; no screener/watchlist UI proof.** 

## Architecture / ops

- **No versioned migrations; no backup-restore proof; no schema_version; `CREATE TABLE IF NOT EXISTS`.** SQLite+DuckDB not PG/Kafka/etc. `apps.api` now uses `erin.market_intel` but not its adapters. **`uv sync` alone insufficient; restore `uv pip install -e ...`.** 
- **No storage quota/retention; no enforced `MAX_*`; DuckDB 2GB + SQLite + app on 8GB not measured.** No perf evidence. 
- Empty packages (`derivatives/fixed-income/quant-*/macro/news/portfolio-risk/governance/shared-types/ai-core/ui-core/workspace`). Empty `services/`,`middleware/`,`pages/`,`tests/{property,contracts,e2e,integration}`. 
- **No LLM/RAG/citation; `/ai` `501`.** No prompt-injection sandbox; `market_intel.ai.tools` not app-wired. 
- **No regulatory/compliance claim. No commercial-use data.** 

## Security

- No TLS in app; no rate limit; no encryption at rest; no secrets vault; local `.env` real keys; `_query_database` (not app-wired) no table allowlist; no security tests; no `pip-audit`/`bandit`/`semgrep`/`gitleaks` gate. See `docs/security/THREAT_MODEL.md`.

## NOT claimed

Not production. Not Bloomberg-equivalent. No fabricated data. No "complete". 
