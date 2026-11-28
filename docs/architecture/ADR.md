# Architecture Decision Records (as-built)

> Existing `docs/adr/` + root `DECISIONS.md` contain more; only decisions reflected in **actual code** are listed. Status = accepted/implemented unless noted.

## ADR-001 Modular monolith, not microservices
**Decision:** single FastAPI process + namespace-package domains. **Rationale:** local-first, 8GB, no proven scale need (master §4). **Evidence:** `apps/api`, `packages/*`, no service mesh. **Consequences:** empty `services/`, no distributed tx. **Note:** root docs claiming Phase-15 microservices are aspirational.

## ADR-002 SQLite + DuckDB, not PostgreSQL/Kafka/ClickHouse
**Decision:** SQLite transactional + DuckDB analytical + Parquet + optional LanceDB. **Rationale:** modest hardware; simplest satisfying requirements. **Evidence:** `core/database.py`. **Contradiction:** `docker-compose` offers **unused Redis**; PostgreSQL commented; many docs claim PG/Kafka/ClickHouse. **No Redis client in app.**

## ADR-003 No versioned migrations (gap)
**Decision:** `CREATE TABLE IF NOT EXISTS`. **Rationale:** simplicity. **Risk:** no schema versioning/rollback; **recommended Phase-1.5 alembic.** (dep present, not wired).

## ADR-004 Honest outputs over complete-looking outputs
**Decision:** never fabricate market data, bid/ask, currency, async PENDING, zero key-rates, adjusted-vs-unadjusted; `null`/`source:"unavailable"`/`warnings`/`501`. **Evidence:** Phase-1 fixes + tests. **This is a hard rule.**

## ADR-005 `adjustment` explicit; only `1d`; adjusted vs unadjusted not mixed
**Decision:** validate; echo applied; inverse-apply `adjustment_factor` on **price** when `none`; volume not assumed; reject unsupported. **Gap:** source data unadjusted (`factor=1`); no corporate actions; no total-return series.

## ADR-006 `Decimal`, no float money; reject invalid
**Decision:** `Decimal(28)`, `Decimal(str(...))`, decimal-string API outputs for new financial endpoints; `422` `wacc<=g` etc. **Gap:** VaR `to_dict` uses `float`; ratio engine not golden-tested. 

## ADR-007 `erin` PEP-420 namespace across many `src` roots
**Decision:** `erin.*` split across `packages/*/src` + `apps/api/src`; `uv` workspace; `tests/conftest` inserts roots. **Issue:** not all distributions installed by base venv; `apps/api` didn't declare `erin-market_intel` (added); **`uv sync` alone removed members — restore `uv pip install -e ...`.** 

## ADR-008 Hardened `SECRET_KEY`
**Decision:** no known default; ephemeral non-prod; production fail-fast. **Evidence:** `config.py`. 

## ADR-009 Honest `501` instead of fake async
**Decision:** unimplemented → `501`, no `PENDING`/`run_id`. **Evidence:** valuation/risk/ai. 

## ADR-010 Provider-adapter framework (partial)
**Decision:** `MarketDataProvider` + `ProviderRegistry`. **Gap:** `apps/api` doesn't use it; no licensing runtime; no IDX feed. 

## ADR-011 No LLM in shipped API; AI not source of truth
**Decision:** keys read; no call; no tool exec; no RAG; no AI→calc override. **Evidence:** `/ai` `501`. 

## ADR-012 Day-count canonicalization
**Decision:** `Bond.year_fraction` canonical; `_year_fraction` delegates; `dv01` honors settlement; `key_rate_duration` not silently zero. **Gap:** not full ISDA; no bootstrapping. 

## ADR-013 `~` expansion for storage paths
**Decision:** `os.path.expanduser().resolve()`. **Fixes silent shadow-DB.** 

## ADR-014 Open ISO-4217 currency
**Decision:** `InstrumentResponse.currency: str`. **Fixes `CHF` reject.** 

## ADR-015 Empty scaffolding packages retained
**Decision:** don't delete; not implemented; don't pretend. (No data loss.)
