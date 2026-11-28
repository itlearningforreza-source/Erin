# Implementation Roadmap (refined from baseline; not a promise)

See `docs/audit/BASELINE_AUDIT.md`. **Phase 1 partially done here.** Status honest.

## Phase 0 — Audit & baseline ✅ (this session)
Forensic audit → `docs/audit/BASELINE_AUDIT.md`; backup `~/.erin-backup-20261127-153610`; no data loss; contradiction report.

## Phase 1 — Audit & stabilization (in progress; core fixes done)
- ✅ startup fix (`.portfolios`); `~` expansion; DuckDB offline; honest outputs; no fake `PENDING`; adjustment/interval; currency/metadata; bond fixes; `create_bond_pricer`; ruff config; **+14 regression tests (65 total passing).**
- Remaining: **versioned migrations + `schema_version`; verify backup restore; `services/`; nested `sqlite_transaction`; `protected_namespaces=()`; lint/type clean changed; provider→HTTP semantics; CI gate; remove/quarantine stray `~`.**

## Phase 2 — Architecture consolidation
Depend `apps/api→erin-market_intel/data-core/data-infra`; **route data through `ProviderRegistry`, not direct yfinance**; error envelope; middleware; ORM consistency; DuckDB config; no empty scaffolding claims.

## Phase 3 — Data foundation
Provider registry fields + licensing runtime; retry/timeout/rate-limit; provenance in API; raw+normalized+adjusted; **corporate actions; reconciliation; quality machine results; freshness; `~`-safe storage; quota; retention; backup.** **Indonesia:** IDX/OJK/BI/BPS adapters behind licensing; IDX instrument master; Indonesian financial normalization. 

## Phase 4 — Financial correctness
**Golden tests** (DCF/FCFE/WACC/DDM/SOTP/ratios/returns/corporate-actions/portfolio/VaR/ES/duration/backtest) vs independent reference; **wire `BondPricer`,`VaREngine`,`StressTestingEngine`,ratio,`DCFEngine` to API honestly**; full day-count+bootstrap; fix `PrecedentTransactions`; quarterly/YTD/TTM/restatement; `float→Decimal`. 

## Phase 5 — Quantitative research
Factor models; optimization (verify `cvxpy`); **realistic backtester + walk-forward + no look-ahead/survivorship + costs**; robustness; statistical engine. 

## Phase 6 — Indonesia intelligence
IDX master; disclosures; **Indonesian financial normalization; banking ratios; sector models; IDR/unit/currency; macro (BI/BPS).** 

## Phase 7 — Professional terminal
Workspace; search; charts; screener; watchlists; portfolio/risk monitor; macro; **no dead controls; `pages/`; `services/api` consistent; `501`→real.** 

## Phase 8 — AI research
Doc ingestion; **RAG; citations; evidence verify; prompt-injection defense; strict tool allowlist; no calc override; no unavailable numbers.** 

## Phase 9 — Autonomous intelligence
Discovery/acquisition/extraction/validation/reconciliation/knowledge/monitoring/research agents + orchestrator; **provider permissions, rate limits, retry, timeouts, resource/storage/API-budget limits, licensing, human approval; no autonomous calc/trade changes.** (`erin.ai_intelligence` skeleton.) 

## Phase 10 — Production hardening
**Migrations+restore; security (rate limit, lockout, revocation, audit, scanning gate, TLS, encryption-at-rest, sandboxed tools, table allowlist); reliability; perf measured on 8GB; docs=actual; observability; deployment.** Only then consider BETA. **PRODUCTION_READY not claimed.**

## Blockers

Licensed IDX/data; live provider verification; backups/migrations; security scanning; no testbed for perf; AI/RAG; adapter wiring. See `docs/limitations/KNOWN_LIMITATIONS.md`.
