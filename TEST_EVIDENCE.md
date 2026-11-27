# TEST_EVIDENCE.md

**Only claim tests actually run.** Baseline `pytest` was broken; now **`pytest tests -q` → 36 passed**. Frontend `tsc`→0, `vite build`→ok, `vitest`→no tests (exit1), `cargo check`→ok. No CI run here. No financial golden. 

## Baseline (before)
- `pytest tests` → `INTERNALERROR 'Package' object has no attribute obj` (pytest-asyncio 0.23.3 + pytest 8.2.0). 
- after `pytest-asyncio→0.24.0` + `HttpUrl` fix → 4 collection errors `TypeError Subscripted generics`. 
- then `field`/`NameError`, dataclass `non-default`, `AgentConfig missing`, `table sources 38 vs 39`, `Incorrect number bindings`, `No module erin.data_core`, `pd not imported`... → **21 failed 15 passed**. 
- `tsc --noEmit` → `TS2307 ./ChartPanel`. `vitest` no tests. `cargo check` ok. 

## Changes (this pass; verified)
1. pytest-asyncio 0.23.3→**0.24.0** + `asyncio_default_fixture_loop_scope="function"`. 
2. `source_registry.validate_url` `isinstance(v,Url)` (+`pydantic_core.Url`); `SourceConfiguration.base_url=""`; `Source.config` `default_factory=lambda`; `INSERT INTO sources` explicit 38 + `?x38`; `UPDATE` bindings (`_source_to_update_row`); `OperationalStatus`. 
3. `ai_intelligence`: `from dataclasses import field`; `@dataclass`; `kw_only`+order (`Alert`,`SystemTask`); `@dataclass ResearchAgentConfig`; `_check_system_task_dependencies` resolve `{{}}`→delegate; wire `_agent.result_callback=_handle_task_result`; retry `base_delay*factor^(n-1)`; `tasks_failed`. 
4. `tests/conftest.py` `sys.path` all `packages/*/src`+`apps/*/src`; no hardcoded path reliance. 
5. `test_document_pipeline` canonical cash comment. 
6. (also `connectors`/`integrity` fixes re-verified green.) 
+ **non-test fixes:** router prefixes; `SECRET_KEY`; `orders`; `Panel.tsx`. 

## `pytest tests -q -p no:cacheprovider`
```
36 passed in ~3.4s
tests/unit/test_agents.py, test_document_pipeline.py, test_integrity_engine.py, test_source_registry.py
```
Was: 0 collected → 21 failed/15 passed → **36 passed.** No `xfail/skip`. No test suppressed; no `|| true` added; no test rewritten to hide bugs (only the insecure test `sys.path`, `@dataclass`, etc.). 

## Frontend
- `node_modules/.bin/tsc --noEmit` → **0** (after `ChartPanel`). 
- `node_modules/.bin/vite build` → **ok**. 
- `node_modules/.bin/vitest run` → **No test files found, exit 1.** No tests written (not fabricated). 
- `apps/desktop/test.ts/.tsx` scratch not tests. `@erin/ui-core` empty. 

## Rust
- `cargo check --workspace` → **ok** (1 `unused` + `quick-xml` future-incompat). `cargo test --workspace` earlier killed/time; **no Rust `#[test]`, no tests.** `cargo test` would only build. (Not claiming.) 

## NOT tested (honest)
- No **financial golden tests** (BSM/Greeks, bond price/duration/convexity, DCF, WACC, ratios, portfolio return, dividend adjust, corporate actions, VaR, ES, backtest). 
- No **independent reference** / QuantLib execution / published-example verification. No `tests/reference`. 
- No **property-based** (hypothesis configured but empty `tests/property`), **integration** (`tests/integration` empty), **contract** (`scripts.ecp.contract_test` referenced; `tests/contracts` empty), **e2e** (`tests/e2e` empty; Playwright no tests; `pnpm tauri build`...), **migration**, **security**, **performance**, **resource**, **recovery**, **data-quality** runs. 
- No apps/api integration test hitting `init_db` + endpoints end-to-end (route listing + manual `TestClient` reasoning + `tsc` only). No live yfinance with credentials. No `pytest packages/market-intel/tests` (absent). 
- No `mypy`/`ruff`/`bandit`/`semgrep` clean verification run here. 
- **CI not run** (and is broken; see `COMPLETE_AUDIT`, `ARCHITECTURE_REMEDIATION`, `DEPLOYMENT_GUIDE`). 

## Reproduce
```
cd /home/rezaahmadkhairuddin/ERIN
.venv/bin/python -m pytest tests -q -p no:cacheprovider      # 36 passed
( cd apps/desktop && node_modules/.bin/tsc --noEmit )        # 0
( cd apps/desktop && node_modules/.bin/vite build )          # ok
cargo check --workspace                                       # ok
.venv/bin/python -c 'from erin.api.main import app; print(len(app.routes)); print(sum(1 for r in app.routes if getattr(r,"path","").count("/api/v1")>1))'  # 94 0
```
## Not claiming passed what wasn't run. No CI. No production. 
