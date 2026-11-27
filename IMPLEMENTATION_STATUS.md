# IMPLEMENTATION_STATUS.md

**Honest, evidence-based. No fake completion percentages. NOT production-ready / institutional-grade / Bloomberg-equivalent / regulatory-compliant.** Baseline `main@c7d6ecc`. This pass = Phase 0 + Phase 1 minimal verified corrections; **not** Phases 2–12. See `COMPLETE_AUDIT.md`, `TECHNICAL_FINDINGS.md`, `FINANCIAL_MODEL_VALIDATION.md`, `SECURITY_ASSESSMENT.md`, `TEST_EVIDENCE.md`, `KNOWN_LIMITATIONS.md`, `UPDATED_ROADMAP.md`.

Classification (Part 1): IMPLEMENTED_AND_VERIFIED / IMPLEMENTED_NOT_VERIFIED / PARTIALLY_IMPLEMENTED / SKELETON / PLACEHOLDER / DOCUMENTATION_ONLY / BROKEN / DUPLICATED / DEPRECATED / NOT_IMPLEMENTED.

## Phase status (honest)
- **PHASE 0 BASELINE AUDIT:** COMPLETE. 
- **PHASE 1 ARCHITECTURE/DEPENDENCY:** PARTIALLY (applied TF-001..TF-005 etc.; rest recommended; no rewrite). 
- **PHASE 2 DATA FOUNDATION:** PARTIALLY_IMPLEMENTED (`data-core`/`data-infra`; **not** production; provider stubs; no licensing; no AS-OF; no full provenance; no corporate actions; no `MOCK` served but `erin.market_intel.api` not served mock). 
- **PHASE 3 INDONESIA:** NOT_IMPLEMENTED (no real authorized BEI/IDX/OJK/BI/BPS; `CurrencyCode.IDR`; IDR unit strings; no rules; no corporate actions; no sector; no IDR FX). 
- **PHASE 4 EQUITY RESEARCH:** PARTIALLY (math; **not wired/golden; valuation bugs; `501/PENDING`; no real reports**). 
- **PHASE 5 QUANT & PORTFOLIO:** PARTIALLY (math; **not wired; portfolio bugs; no golden; `ai` synthetic; no FX**). 
- **PHASE 6 FIXED INCOME & DERIVATIVES:** PARTIALLY (math; **`YieldCurveBuilder` fabricated; not wired; `501`; no golden**). 
- **PHASE 7 BACKTESTING:** PARTIALLY (event-driven; **execution/slippage bugs; not Part-9 complete; no walk-forward verified; no live**). 
- **PHASE 8 MACRO & NEWS:** PARTIALLY_IMPLEMENTED/NOT (stubs; **`FRED sample` fabricated; `news-intel` empty; no real Indonesia**). 
- **PHASE 9 AI RESEARCH:** PARTIALLY + **CRITICAL `ai/tools`**; **not grounded; `MOCK`; no injection; `501`; `ai_intelligence` working dataclass but not connected.** 
- **PHASE 10 TERMINAL:** PARTIALLY (frontend `tsc`+build; **not every action; placeholders; no tests**). 
- **PHASE 11 SECURITY/RELIABILITY:** PARTIALLY + **CRITICAL; `SECRET_KEY` fixed; rest not; no production.** 
- **PHASE 12 PRODUCTION EVIDENCE:** NOT. 

## Applied changes (this work, verified `git diff` + re-run tests)
Router `/api/v1` double-prefix; `pytest-asyncio 0.24.0` + `asyncio_default_fixture_loop_scope`; `HttpUrl`→`Url`; `SourceConfiguration`; `sources` INSERT/UPDATE; `OperationalStatus`; `field`; `@dataclass`/`kw_only`; `ResearchAgentConfig`; `_check_system_task_dependencies`; `result_callback`; retry; `tasks_failed`; `tests/conftest.py`; `SECRET_KEY` model_validator + no insecure default + local rotate; `orders` honest 501; `ChartPanel`; `NewsPanel` honest; `_fetch_kemenkeu`; `_parse_excel`; `OperationalStatus`; `_detect_unit`; `_parse_numeric_value`; `_identify_concept`; `QuarantineManager.release`; `consensus_value`; `providers_agree`; negative-price dedup; `_fetch_kemenkeu`; README honesty; `.gitignore !.env.example`. (See `TECHNICAL_FINDINGS`.) 

## NOT applied (documented; not done honestly)
No full rewrite; no mock removal of `erin.market_intel.api`; no `Dockerfile`; no CI repair; no `uv` workspace; no migrations; no `model_config`; no `_execute_python` removal; no `market_intel.security` wiring; no `YieldCurveBuilder` real; no `DCF_FCFE`/RI; no `_detect_unit` scaling; no FX; no portfolio ledger rewrite; no frontend tests; no `@erin/ui-core`; no Indonesia; no golden; no production; no `mypy/ruff` clean; no `Docker`. 

## Feature evidence registry
Feature IDs → source/test paths → status (see `FEATURE_REGISTRY.md` + `COMPLETE_AUDIT`): 
- F-AUDIT: docs. F-TEST-BASELINE: `tests/`,36 passed. F-API-ROUTING: `apps/api`,`app.routes`. F-SECRET-KEY: `core/config.py`. F-ORDERS-HONEST: `market-intel/.../orders.py`. F-DATA-CORE-FIXES: `source_registry.py`. F-AI-INTEL-FIXES. F-FRONTEND-BUILD: `apps/desktop`,`tsc`,`vite`. 
- **Not COMPLETE** per Part 19 (correctness+failure+integration+contract+workflow+security+resource+limitations+evidence). 

**Not institutional readiness. Not production readiness. Not regulatory compliance. Not Bloomberg-equivalent.** 
