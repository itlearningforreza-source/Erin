# TECHNICAL_FINDINGS.md

Evidence-based. Each finding: **File**, **Symbol**, **Problem**, **Severity**, **Business impact**, **Technical impact**, **Reproduction**, **Recommended fix**, **Regression test**. Honesty: no claim of full resolution; see `COMPLETE_AUDIT.md`. No secrets printed.

---

### TF-001 Test suite could not collect; baseline broken
- **File:** `pyproject.toml`, `packages/data-core/.../source_registry.py`, `packages/ai-intelligence/.../agents/*.py`, `tests/unit/*.py`
- **Symbol:** `pytest-asyncio==0.23.3`, `Source.validate_url`, `DiscoveryAgentConfig`, `AcquisitionAgentConfig`, `ExtractionAgentConfig`, `KnowledgeAgentConfig`, `VerificationAgentConfig`, `ResearchAgentConfig`, `Alert`, `SystemTask`, `SourceConfiguration`, `Source.config`
- **Problem:** `pytest-asyncio 0.23.3` + `pytest 8.2.0` `'Package' object has no attribute obj`; `isinstance(v, HttpUrl)` (pydantic v2 `Annotated`, not a class); `field(...)` used w/o `from dataclasses import field`; dataclass non-default-after-default ordering; `SourceConfiguration.base_url` required + `Field(default_factory=SourceConfiguration)`; `INSERT INTO sources VALUES (?x39)` vs 38 cols; `INSERT`/`UPDATE` binding counts; `_check_system_task_dependencies` compares unresolved `{{...}}` `depends_on`; orchestrator agents not wired `result_callback`; hardcoded `/home/rezaahmadkhairuddin/...` in tests.
- **Severity:** CRITICAL (no tests = no verification)
- **Business impact:** silently broken software shipped; HEAD claims "all acceptance criteria met / tests passing" unverifiable.
- **Technical impact:** 0 collected → then 21 failed/15 passed → **36 passed** after fixes.
- **Reproduction:** `git stash` my changes; `.venv/bin/python -m pytest tests` → INTERNALERROR. Apply fixes → 36 passed.
- **Recommended fix:** bump pytest-asyncio≥0.24; `isinstance(v, Url)`; `from dataclasses import field`; `@dataclass(kw_only=True)` + order; `base_url=""`; `default_factory=lambda`; explicit 38-col INSERT + correct UPDATE bindings; resolve `{{}}` then delegate; wire `result_callback`; `tests/conftest.py` `sys.path`; `asyncio_default_fixture_loop_scope`.
- **Regression test:** `tests/` full run `pytest tests -q` == 36 passed. (Added `tests/conftest.py`.)

### TF-002 API routes double-prefixed
- **File:** `apps/api/src/erin/api/main.py`, `apps/api/src/erin/api/routers/*.py`
- **Symbol:** `include_router(..., prefix="/api/v1/X")` + `APIRouter(prefix="/api/v1/X")`
- **Problem:** route + include both prefixed → `/api/v1/X/api/v1/X/...`.
- **Severity:** CRITICAL
- **Business impact:** `/api/v1/auth/login`, `/api/v1/watchlists`, `/api/v1/portfolios`, `/api/v1/risk`, `/api/v1/admin`, `/api/v1/fixed-income`, `/api/v1/derivatives`, `/api/v1/valuation`, `/api/v1/workspace`, `/api/v1/ai` → **404**; HEAD "frontend successfully calls API" unverifiable; frontend `api.ts` calls single `/api/v1/...`.
- **Technical impact:** 94 routes; `Body_*_api_v1_X_api_v1_X_*` generated.
- **Reproduction:** `python -c 'from erin.api.main import app; print(sorted(r.path for r in app.routes))'` → `/api/v1/auth/api/v1/auth/login` etc. (now fixed).
- **Recommended fix:** router `APIRouter(tags=...)`; keep `include_router` prefix. `admin`,`ai`,`auth`,`derivatives`,`fixed_income`,`portfolio`,`portfolios`,`risk`,`valuation`,`watchlists`,`workspace`.
- **Regression test:** assert `not p.count('/api/v1')>1` for all `app.routes`; `GET /api/v1/auth/login` etc. not 404. (**applied**).

### TF-003 Insecure hardcoded `SECRET_KEY`
- **File:** `apps/api/src/erin/api/core/config.py`
- **Symbol:** `Settings.SECRET_KEY`
- **Problem:** `os.getenv("SECRET_KEY", "your-super-secret-key-change-in-production-min-32-chars")`, no length/production check; `DEBUG=true`; `HS256`; `.env` had same public default; `os.getenv` evaluated before pydantic `.env`.
- **Severity:** CRITICAL
- **Business impact:** forge JWT / take over accounts; `get_current_user` (no `is_active`, refresh-as-access).
- **Technical impact:** known symmetric key in source; public.
- **Reproduction:** `settings.SECRET_KEY == 'your-super-secret-key-change-in-production-min-32-chars'` was `True`. (no value printed).
- **Recommended fix:** no default; production `ValueError`; require ≥32; reject known insecure; ephemeral random in non-prod; `model_validator`. `SECRET_KEY` via env/`.env`. (**applied**; local `.env` key rotated, not printed.)
- **Regression test:** `Settings(APP_ENV='production', DEBUG=false, SECRET_KEY='')` raises; `_FORBIDDEN_SECRET_KEYS` raises; prod short key raises. 

### TF-004 Fabricated order/fill output (order placement)
- **File:** `packages/market-intel/src/erin/market_intel/api/routers/orders.py`
- **Symbol:** `create_order`, `get_orders`, `get_order`, `cancel_order`, `get_order_fills`
- **Problem:** hardcoded `AAPL BUY LIMIT 100 @150`, `status=PENDING/FILLED`, `ord_1`, `fill_1`, `2024-01-15T10:00:00Z`, `"Order cancelled"`, `order: dict` (no validation), `OrderCreate`/`OrderResponse` mismatched, duplicated imports; **not connected to any broker/OMS; returns success when nothing happened.**
- **Severity:** CRITICAL (honesty + safety; Part 9)
- **Business impact:** implies orders accepted/filled; risk; "no fake APIs/hardcoded outputs" violated.
- **Technical impact:** no persistence; no real execution.
- **Reproduction:** `POST /orders/` returns pretend `PENDING`; `GET /orders/` returns `FILLED ord_1`. (fixed.)
- **Recommended fix:** **rewrite honest** `501 Not Implemented` + empty lists; `OrderCreate` validation; **live order placement disabled; no AI autonomous trades.** (**applied**). Better: **remove router + `erin.market_intel.api`.**
- **Regression test:** `POST /orders/`→501; `GET /orders/`→`[]`; no fabricated `AAPL/ord_1/fill_1/150`. 

### TF-005 `erin.market_intel.api` is a hardcoded MOCK app (competing duplicate)
- **File:** `packages/market-intel/src/erin/market_intel/api/**`, `packages/market-intel/src/erin/api_entry.py`
- **Symbol:** routers `market_data/fundamentals/news/watchlists/portfolios/risk/analytics/charts/instruments`, `create_app`
- **Problem:** `source:"MOCK"`, `150.25`,`FIGI_AAPL`,`AAPL/MSFT`,`Tim Cook`,`revenue 383285000000`,`VaR 14654`,`sharpe`,`pnl -350000`,`unrealized_pnl_pct` inconsistent, `unrealized_pnl`, `confidence .85`, hardcoded timestamps; no auth; no persistence; **second FastAPI app `erin.market_intel.api.main:app`.**
- **Severity:** CRITICAL
- **Business impact:** fabricated financial data; competing implementation; confusion (HEAD says "dual fixed" but not removed).
- **Technical impact:** not the served app (`erin.api.main:app`) but shipped + importable + `erin.api_entry`.
- **Reproduction:** grep `MOCK`/`AAPL` in `market_intel/api/routers`.
- **Recommended fix:** **remove `erin.market_intel.api` + `api_entry`, or hard-disable**; serve only `erin.api.main:app`. (orders honest applied; rest documented.)
- **Regression test:** no `source="MOCK"`/hardcoded `AAPL` in any served router; `import erin.api_entry` removed. 

### TF-006 Fabricated yield curve
- **File:** `packages/market-intel/src/erin/market_intel/fixed_income/analytics.py`
- **Symbol:** `YieldCurveBuilder._build_nelson_siegel/_build_svenssson/_build_cubic_spline/_build_linear`, `get_zero_rates`
- **Problem:** all return `curve[tenor]=Decimal('0.04')+Decimal(tenor)*Decimal('0.002')` for `[1,2,3,5,7,10,20,30]`; `# Return dummy curve`; `instruments` ignored; no bootstrapping/optimization; `get_zero_rates` passthrough; apps/api `/fixed-income/.../analytics→501`.
- **Severity:** CRITICAL
- **Business impact:** invented rates presented as a real curve; bond/forward/scenario wrong.
- **Technical impact:** not reproducible from data.
- **Reproduction:** `YieldCurveBuilder().add_swap(...);.build(); print(curve)` → `0.04+0.002t`.
- **Recommended fix:** real bootstrap (Nelson-Siegel/Svensson/spline) from instruments; reject empty; no dummy; wire apps/api.
- **Regression test:** known instruments→known curve; empty→raise; not `0.04+0.002t`; golden reference.

### TF-007 `ai/tools.py` AI-tool safety + fabricated numbers
- **File:** `packages/market-intel/src/erin/market_intel/ai/tools.py`
- **Symbol:** `_get_market_data`, `_get_fundamental_data`, `_calculate_var`, `_run_stress_test`, `_optimize_portfolio`, `_run_factor_analysis`, `_execute_python`, `_query_database`, `_http_request`, `ToolExecutor.execute`, `ApprovalManager`
- **Problem:** `_get_market_data→price=100`; `_get_fundamental_data→{}`,`_calculate_technical_indicators→{}`,`_run_backtest→{}`,`_search_news→[]`,`_run_factor_analysis→alpha=0,r_squared=0`; **unseeded synthetic `np.random.normal`** for VaR/stress/optimize ("Mock portfolio returns"); `FactorModelType` mismatch; **`_execute_python` arbitrary code + `env={**os.environ}` + `subprocess` + "sandboxed" false**; **`_query_database` raw SQL + `LIMIT` injection + not read-only**; **`_http_request` SSRF**; `allowed_roles` not checked; `sandbox_profile` not enforced; `HIGH/CRITICAL→PENDING_APPROVAL` but `ApprovalManager.approve` doesn't verify approver; `_store_audit` raw.**
- **Severity:** CRITICAL
- **Business impact:** AI invents numbers; RCE; secret exfil; SSRF; SQLi; "AI must not invent financial numbers", "no AI autonomous trades", injection defenses.
- **Technical impact:** apps/api `/ai/tools/execute` currently no-op (not wired) but `create_tool_executor` shipped.
- **Reproduction:** `await _execute_python({'code':'import os;print(os.environ)'})`; `_query_database(query='SELECT * FROM users',...)`; `_http_request(url='http://169.254.169.254/')`.
- **Recommended fix:** no synthetic; call real engines; `execute_python` removed/sandboxed (no env); read-only `SELECT`+allowlist; `_http_request` allowlist+scheme+IP+size; enforce `allowed_roles`/`sandbox_profile`/approval; injection-defense; tool allowlist; read-only default.
- **Regression test:** `_get_market_data` no `100.0`; VaR reproducible seeded; `_execute_python` removed; `_query_database` rejects non-SELECT + injection; `_http_request` blocks metadata IP; `allowed_roles`.

### TF-008 Portfolio ledger correctness
- **File:** `packages/market-intel/src/erin/market_intel/portfolio/domain.py`, `apps/api/src/erin/api/routers/portfolios.py`, `packages/market-intel/src/erin/market_intel/application/portfolio_service.py`, `trading/backtest.py`
- **Symbol:** `Portfolio.add_transaction`, `Position`, `CashBalance`, `get_total_value`, `get_realized_pnl`, `get_weights`, `PortfolioService`, `remove_position`, `add_transaction`, `ExecutionSimulator`, `record_trade`, `PaperTradingEngine`
- **Problem:** `cash.amount += transaction.net_amount` on BUY; `net_amount` BUY=`gross+commission+fees`; no FX; `base_currency` not applied; `pos.figi in quotes` vs symbol-keyed; `PositionSide.SHORT` not signed; `get_realized_pnl`=cashflow; `PortfolioService.get_portfolio/save_portfolio→pass`; apps/api `add_transaction` doesn't update cash/positions; **`remove_position` no `user_id` (IDOR)**; `ExecutionSimulator` BUY@high/SELL@low + slippage + `min_commission` ignored + `allow_short` ignored + `record_trade` double slippage; `PaperTrading` synthetic.
- **Severity:** CRITICAL
- **Business impact:** P&L/cash wrong; multi-currency wrong; shorts wrong; IDOR; backtest invalid.
- **Technical impact:** `Decimal` mostly but no FX; `float` in `OrderCreate`.
- **Reproduction:** `portfolio.add_transaction(BUY ...)`, `get_total_value`, check `cash`.
- **Recommended fix:** BUY `-=net`, SELL `+=net`; apply fees once; FX to base; key by `figi`+symbol; short sign; realized PnL matching; persistence; ownership check; fix backtest execution + slippage + `min_commission` + `allow_short`.
- **Regression test:** golden ledger; FX; short; IDOR; backtest no double-slippage. **(not applied; documented)**

### TF-009 Valuation correctness + not wired
- **File:** `packages/market-intel/src/erin/market_intel/valuation/engine.py`, `apps/api/src/erin/api/routers/valuation.py`
- **Symbol:** `DCFEngine.calculate_fcff`, `run_dcf`, `WACCCalculator`, `apps api /valuation`
- **Problem:** `max(fcff,0)`; `terminal_ebitda = revenue_growth_years[-1]*ebitda_margin*revenue` (growth vs revenue); `equity_value=EV-net_debt+cash`; `net_debt`/`cash` semantics; no FX; **`DCF_FCFE` & Residual Income not implemented**; apps/api `POST /models→501`,`POST /runs→PENDING`,`GET /models→[]`,`GET /models/{id}→404`.
- **Severity:** CRITICAL
- **Business impact:** intrinsic value wrong; no DCF_FCFE/RI; not usable end-to-end.
- **Technical impact:** `Decimal`; not async-wired.
- **Reproduction:** `DCFEngine().run_dcf(...)`.
- **Recommended fix:** no FCFF clamp; correct terminal revenue; `EV - net_debt` (define net_debt incl. cash; no +cash); `DCF_FCFE`; `RI`; wire apps/api + governance.
- **Regression test:** golden DCF FCFF/FCFE + terminal; not clamped; cash once; `DCF_FCFE`; `RI`. **(not applied; documented)**

### TF-010 Unit/currency inconsistency; no FX; no unit scale; float vs Decimal
- **File:** `domain/interfaces.py`, `apps/api/.../models`, `document_pipeline.py`, `portfolio/domain.py`, `market_data.py`, `apps/api/.../market_data.py`
- **Symbol:** `CurrencyCode`, `Bar`, `Position`, `Portfolio`, `FinancialStatement`, `_detect_unit`, `unit`, `document_pipeline`, `get_real_time_quotes`, `adjusted_quotes`
- **Problem:** `CurrencyCode.IDR` + `USD` defaults; `Bar` no currency; no FX; no `unit_scale`/thousands/millions; `document_pipeline` string unit + fragile `'m'/'t'`, no scaling; `Bar` `float` (apps/api) vs `Decimal`; apps/api hardcodes `"USD"`; `IDR` default in doc vs `USD`; ratios assume consistent units; **IDR not really supported.**
- **Severity:** HIGH/CRITICAL (Part 4.4/5)
- **Business impact:** Indonesia-first not met; wrong totals.
- **Technical impact:** no conversion.
- **Reproduction:** mixed-currency `Portfolio`, `_detect_unit`, `Bar`.
- **Recommended fix:** explicit `currency`+`unit_scale`, FX engine, `Decimal`, consistent; IDR scaling. 
- **Regression test:** IDR/thousands/millions; FX; no silent default. **(not applied; documented)**

### TF-011 Authentication & authorization gaps
- **File:** `apps/api/src/erin/api/routers/auth.py`, `apps/api/src/erin/api/core/config.py`, `apps/api/src/erin/api/main.py`, `apps/api/src/erin/api/routers/{admin,portfolios,risk,valuation,market_data,instruments,companies,fixed_income,derivatives,data_health}.py`, `packages/market-intel/.../security/*`
- **Symbol:** `get_current_user`, `get_current_active_user`, `register`, `login`, `refresh`, `logout`, `verify_mfa`, `apps api`, `admin`, `remove_position`, `risk`, `market_intel.api`
- **Problem:** **MFA not verified on login; no account lockout (`failed_login_attempts` reset, `locked_until` never set); refresh token usable as access; no `is_active`; no revocation; `PASSWORD_*` unused; no rate limit; `logout` no-op; `get_current_user` no `type`; `admin` `"ADMIN" in roles` substring on JSON string; `portfolios.remove_position` no `user_id` (IDOR); `risk` results not scoped; many routers no auth; `market_intel.api` no auth; `market_intel.security` not wired.**
- **Severity:** CRITICAL
- **Business impact:** account takeover; unauthorized access; data theft.
- **Technical impact:** JWT/argon2 real but controls missing.
- **Reproduction:** login `mfa_enabled` + `mfa_code='x'`; refresh token as `Authorization: Bearer`; `roles='["SUPERADMIN"]'` admin; `DELETE /api/v1/portfolios/X/positions/Y` cross-user.
- **Recommended fix:** `totp.verify`, lockout, `type==access`, `is_active`, revocation/`token_version`, rate limit, `json.loads(roles)`, ownership, global auth, wire `market_intel.security`, password policy, `model_config`. 
- **Regression test:** MFA invalid rejected; refresh-as-access rejected; inactive rejected; `SUPERADMIN` not admin; IDOR; rate limit. **(not applied; documented; `SECRET_KEY` partly applied)**

### TF-012 `_execute_python` / `_query_database` / `_http_request` (SQLi, SSRF, RCE)
covered TF-007. **Severity CRITICAL.** apps/api `/ai/tools/execute` no-op currently; `ToolExecutor` shipped. 

### TF-013 SSRF in `data-core`
- **File:** `packages/data-core/src/erin/data_core/connectors.py`, `.../discovery_engine.py`
- **Symbol:** `RestApiConnector`, `SitemapConnector`, `RssFeedConnector`, `DocumentConnector`, `fetch`, `urljoin`, `fetch_from_source`, `_fetch_*`
- **Problem:** no URL allowlist; `base_url` str; `urljoin`; `_fetch_ojk`/`_fetch_generic` "scraping"; `_fetch_kemenkeu`→`_fetch_generic`; no scheme/host/IP filter; no rate limit; `OperationalStatus` check; `_fetch_*` `OperationalStatus`. `_fetch_kemenkeu` honesty partly applied.
- **Severity:** HIGH
- **Reproduction:** `Source(base_url='http://169.254.169.254/...', operational_status=ACTIVE)`.
- **Recommended fix:** allowlist; block private/metadata IPs; scheme; DNS; size; no `_fetch_ojk` reuse; no prohibited scraping; **no auth/paywall bypass**; licensing.
- **Regression test:** SSRF blocked; `_fetch_kemenkeu` uses Kemenkeu. **(partly applied; rest documented)**

### TF-014 Data licensing / provenance / no corporate actions / no AS-OF
- **File:** `data-core/.../source_registry.py`, `market-intel/adapters/*`, `apps/api`, `domain`, `FINANCIAL_METHODOLOGY`, `DATA_LICENSE_REGISTER`, `KNOWN_LIMITATIONS`
- **Problem:** `yfinance` **unofficial scraping**; `IDX api.idx.co.id`/`api.bi.go.id`/`api.bps.go.id` `authentication=NONE,licensing=OPEN_DATA,realtime` **no evidence**; no commercial/redistribution/caching/retention; no per-record license/quality; no bitemporal AS-OF; no applied corporate actions; `adjustment` ignored; `FIGI_`; `source=MOCK/unavailable`; no `unit_scale`; `FRED`... 
- **Severity:** CRITICAL (data trust + licensing)
- **Reproduction:** `INDONESIA_DEFAULT_SOURCES`; `yfinance`; `adjusted_quotes`.
- **Recommended fix:** verify licensing; `yfinance` not production; real BEI/IDX/OJK/BI/BPS authorized connectors; provenance; AS-OF; corporate-action engine; no unofficial scraping.
- **Regression test:** no `OPEN_DATA` without evidence; `yfinance` not production; corporate actions; AS-OF. **(documented)**

### TF-015 `FRED` / `AlphaVantage` / `OpenBB` / `SECEdgar` stubs + shadowed defs + fabricated provenance
- **File:** `packages/market-intel/src/erin/market_intel/adapters/{fred,alpha_vantage,openbb,sec_edgar,yfinance}.py`, `registry.py`
- **Problem:** **duplicate defs last-wins nullify real code**; FRED `get_quotes→{}/get_history→[]/get_calendar→empty`, `get_series` `pd` not imported, no `pandas`; AlphaVantage `health_check→True/search→[]/get→None/get_quotes→{}/get_history→[]`, real `_request` dead, `async with session`; `FRED_/AV_/FIGI_`; hardcoded `USD`; `DAY`;`adjustment=none`; `FRED...FRED`; SEC `us-gaap/2023`, stubs; `ProviderRegistry.get_default` double→string; `get_enabled_providers` inverted; no Polygon/TwelveData/Finnhub/IEX. **yfinance apps/api bypasses adapter.**
- **Severity:** CRITICAL
- **Recommended fix:** remove duplicates; implement real or remove stubs; import `pandas`; session lifecycle; real `FIGI`; `figi`; `adjustment`; `multi-freq`; `calendar`; provider registry; `require_api_key`.
- **Regression test:** no shadowed defs; `get_series` real; providers not falsely `health_check→True`. **(documented)**

### TF-016 Financial statement not persisted; no normalization/AS-OF/restatement; no Indonesian specifics
covered + `FinancialStatementsService`, `apps/api`. `unit`, `is_restated`, `consolidated`, `currency`. **Severity HIGH.** **not applied.**

### TF-017 `FinancialDataValidator` / `CrossProviderReconciler` correctness
- **File:** `data-core/.../integrity.py`
- **Problem:** `consensus_value` type; `unsupported operand str-float`; `test_reconcile_with_consensus`; negative-price dedup; `_compute_reconciliation`. **partly fixed** (consensus float, providers_agree, negative-price dedup, quarantine release). **No justified averaging; no source-priority; no quarantine policy.**
- **Severity:** MEDIUM. **partly applied.**

### TF-018 `market_data` apps/api honesty + `adjusted` + `realtime`
- **File:** `apps/api/src/erin/api/routers/market_data.py`, `packages/data-infra/.../storage/duckdb.py`, `packages/market-intel/.../adapters/yfinance.py`
- **Problem:** `"currency":"USD"`, `bid=ask=last`, `datetime.utcnow`, `volume=0`, `last=None`, `source=yfinance/unavailable`, `interval`/`adjustment` ignored, `adjusted_quotes` always read + `adjusted_quotes`... yfinance `hist` not `auto_adjust`, `adjusted_quotes`... no `MOCK` in served app but `source=unavailable`, `/ws` not real, no `real-time` label honestly, no auth. **`adjusted_quotes` `adjustment`.** apps/api uses `yfinance` directly + `float`.
- **Severity:** HIGH. **not applied.**

### TF-019 Frontend breakage + fabrication + placeholders + unwired controls
- **File:** `apps/desktop/src/components/Panel.tsx`, `apps/api...`, `apps/desktop/src/...`, `apps/desktop/vite.config.ts`, `apps/desktop/test.ts/.tsx`, `apps/desktop/src/components/{NotebookPanel,SettingsPanel}`...
- **Problem:** dangling `ChartPanel` (was removed; **fixed**); **fabricated `NewsPanel` Reuters/Bloomberg/WSJ (removed→honest)**; `NotebookPanel` placeholder; `SettingsPanel` unwired `<select>`; `PanelType='chart'`...; no tests; broken `@erin/ui-core` alias `apps/packages`; `@erin/ui-core` empty; `apps/api`... ; `tsc` now passes; `vitest` no tests; **no "every visible action works".** Frontend `api.ts` double... now API fixed. 
- **Severity:** HIGH. **partly applied.**

### TF-020 No tests / no golden / no CI working / no migrations / no Dockerfile / no Indonesian engine / not production
- **Problem:** only 36 unit tests `data-core`/`ai-intelligence`; no property/integration/contract/e2e; no financial golden (BSM/bond/DCF/WACC/ratio/portfolio/VaR/dividend/corporate); no `QuantLib` check; CI broken (TF); no `Dockerfile`; no Alembic; **not Indonesia-first; no regulatory compliance; no production readiness.** 
- **Severity:** CRITICAL. 

### TF-021 Packaging / `erin` namespace not installed; `class Config`; `HttpUrl`; pydantic v1 idioms
**Severity HIGH. `tests/conftest` + docs; `validate_url` fixed; `class Config`→recommend `model_config`.** 

### TF-022 Docs overclaim + contradictions
**README `PRODUCTION-READY`/`SOX`/`SOC2`/`Zero Trust`/`RS256`... honesty edits applied; `DATABASE_SCHEMA` missing `.sql`; CI artifacts; `commit_msg.txt`; HEAD message vs actual.** 

### TF-023 Pre-existing `RuntimeError: no running event loop` / `Event loop is closed` async teardown noise in `ai_intelligence` `BaseAgent._worker_loop`
**Severity MEDIUM.** `_worker_loop` not cancelled on `stop()`; tests still pass but noise + `ImportError sys.meta_path`. Recommend `asyncio` cancel + `CancelledError` handling + `stop` join. 

### TF-024 `admin` substring RBAC + `portfolio.py` DUPLICATED + `portfolios`... 
covered TF-011 + `portfolio.py`. **`apps/api/routers/portfolio.py` not mounted.** 

---

## Regression evidence

`pytest tests -q` → **36 passed**. `tsc --noEmit`→0. `vite build`→ok. `cargo check --workspace`→ok. `git diff` recorded. No secrets. No fabricated claims.
