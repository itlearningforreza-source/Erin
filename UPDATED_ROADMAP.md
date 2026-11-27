# UPDATED_ROADMAP.md

Honest. **Not all phases. No fake completion %.** Baseline `main@c7d6ecc`. Current change = Phase 0 + Phase 1 minimal verified. 

## Phase 0 — Baseline audit ✅ (this work)
COMPLETE_AUDIT, TECHNICAL_FINDINGS, module inventory, honesty gaps, broken CI, no Dockerfile, no tests, no golden, security findings. 

## Phase 1 — Architecture/dependency consolidation (partial ✅ + recommendations)
- **Applied:** API double-prefix fix; `SECRET_KEY`; `pytest-asyncio`+test baseline; `erin.data_core` correctness; `ai_intelligence`; `orders`; `Panel`; README honesty; `.gitignore`. 
- **Next:** remove `erin.market_intel.api`+`api_entry`+`portfolio.py`; single app; `uv` workspace+`uv sync`; `model_config`; `erin-*` install; no hardcoded paths; `Dockerfile`; migrations; `market_intel.security` wire; no duplicate. 

## Phase 2 — Data foundation (PARTIAL; **highest priority next**)
`SourceRegistry` (fixed) but **`IDX/BI/BPS` unofficial `OPEN_DATA realtime`→verify/no production; real licensed connectors; provenance fields; AS-OF; quality; reconciliation policy; no silent missing; no `FIGI_`; `source=MOCK` removal (market_intel.api); no unofficial scraping production; `data-core` SSRF; `FRED` stubs; `yfinance`→not production; `FRED sample` removal; `document_pipeline` unit scaling; `adjusted_quotes`; corporate-action engine; storage lifecycle; backup; `DATA_LICENSE_REGISTER`.** 

## Phase 3 — Indonesia market foundation (NOT done)
Real **authorized BEI/IDX, OJK, Bank Indonesia, BPS, Kemenkeu**; instrument master; **IDR + `unit_scale` + no FX→FX**; versioned effective-dated **Indonesian market rules** (calendar/sessions/boards/lot/tick/price-limits/suspension/auction/settlement/fees/taxes); **corporate actions** raw/split/total-return no double count; Indonesian statements (annual/quarterly/interim/restatement/consolidated/parent; IDR/thousands/millions/billions; per-share); sector intelligence. 

## Phase 4 — Equity research (partial engine; not wired/golden)
Normalized statements; ratios (fix valuation/growth/unit); **DCF FCFF/FCFE fixes + Residual Income + scenario; `501/PENDING`→real; governance; reports; no universal DCF for banks; peer.** 

## Phase 5 — Quant & portfolio (partial; not wired)
**fix portfolio ledger (cash/FX/short/realized/persistence); no synthetic in `ai/tools`;** factor data; no fake Barra; optimization covariance + OOS vs naive; MC seed + convergence; **not `market_intel.api`.** 

## Phase 6 — Fixed income & derivatives (partial; not wired/golden)
**fix `YieldCurveBuilder` (no dummy); `clean`; `except→0`; real bootstrap NS/NS-Svensson; `d1`; `implied_vol`; apps/api `501`→real; no live without licensed.** 

## Phase 7 — Backtesting (partial; fix)
**`ExecutionSimulator` (BUY@high/SELL@low, `min_commission`,`allow_short`,slippage double); Point-in-time; no-lookahead; survivorship; delisted; corporate actions; costs; `PaperTrading` not synthetic; walk-forward/purged/OOS; live disabled; no AI trades.** 

## Phase 8 — Macro & news (partial stub; not real)
**remove `FRED sample`; real Indonesia-first + global macro; AS-OF/revision/actual-vs-forecast; source-governed news; no copyrighted full; injection; event studies; `news-intel`.** 

## Phase 9 — AI research (partial; **not grounded; not safe**)
**`market_intel.api` mock removal; `ai/tools` no synthetic; no `_execute_python`/SQLi/SSRF; `allowed_roles`/sandbox/approval; prompt-injection; RAG citations + no fabricated; `501`→real; `_mock_generate`→real-or-honest; apps/api no-op.** `ai_intelligence` agents working (dataclass) but **not connected to real sources.** 

## Phase 10 — Terminal UX (partial; not every action works)
**`ChartPanel`; no fabricated `NewsPanel`; `Notebook`/`Settings` placeholder; unwired controls; `@erin/ui-core`; alias; no frontend tests; `vitest`; no virtualized verified; no real-time; `api.ts`.** 

## Phase 11 — Security & reliability (partial; **not production**)
**MFA/lockout/refresh-as-access/`is_active`/revocation; RBAC `json.loads`+not substring; no IDOR; no rate limit; no SSRF; no `_execute_python`; `SECRET_KEY`(applied); `model_config`; `DEBUG`; no global auth; `market_intel.security`; no encryption/TLS verified; no `Dockerfile`; CI; migrations; backup; observability; `asyncio` teardown; `pip-audit`.** No compliance. 

## Phase 12 — Production evidence (NOT done)
No `Dockerfile`, no CI green, no golden, no independent review, no benchmarks published, no `Docker`/k8s applied, no `SOX/GDPR/SOC2/MiFID`, no production readiness. 

## Realistic immediate priorities
1. Keep 36-test baseline; **do not regress.** 2. Phase 2 data foundation + honest no-`MOCK` + `FRED`/`FRED-sample` + SSRF + licensing + AS-OF. 3. **Fix TF-006..TF-011** + golden tests. 4. Phase 3 Indonesia. 5. single app + packaging + `Dockerfile` + CI + migrations + `SECRET_KEY`. 

**Not Bloomberg. Not institutional. Not production. Not regulatory compliant.** 
