# Advanced Analytics, Data Sources, AI Agents, Crypto Trading

This document describes what is **actually implemented and tested** in ERIN, and
is explicit about what is **not**. It does not override `docs/limitations/KNOWN_LIMITATIONS.md`.
Not investment advice.

## Architecture (unchanged)

Tauri 2 + React 18 + TS desktop (`apps/desktop`) → FastAPI (`apps/api`) →
`erin.market_intel` / `erin.ai_intelligence` → SQLite/DuckDB. Local-first.

## 1. Advanced analytics

### DCF (already shipped, unchanged)
- `POST /api/v1/valuation/dcf`. Real `DCFEngine` (FCFF), `Decimal(28)`, Gordon /
  exit-multiple, `WACC > g`, `EV - net_debt`, no cash double-count, exact
  decimal-string output, `422` on invalid. **No market data injected; caller
  supplies inputs.** Golden-tested.
- UI: **+ DCF** panel.

### Portfolio optimization (newly wired)
- `POST /api/v1/optimize/portfolio`, `GET /api/v1/optimize/methods`.
- Wraps `erin.market_intel.quant.optimization.OptimizationEngine` (scipy SLSQP).
- Methods: MEAN_VARIANCE, MIN_VARIANCE, MAX_SHARPE, MAX_RETURN, RISK_PARITY,
  HRP, BLACK_LITTERMAN, MAX_DIVERSIFICATION, MIN_CVAR, MAX_UTILITY.
- **No fabricated returns.** Caller supplies `assets` + `returns` (periods ×
  assets). Annualized `mu` (×periods_per_year) + annualized covariance are used
  on a consistent scale. `success`/`message` from scipy surfaced. **Not advice.**
- Honest fixes applied: `np.mean(..., axis=1)` → `axis=0` (per-asset mean) in
  `_prepare_constraints`/`optimize_hrp`/`efficient_frontier`; added
  `OptimizationConfig.periods_per_year` (default 252; use 365 for crypto).
- UI: **+ Optimize** panel.
- Tests: `tests/unit/test_optimization_ppy.py`, `tests/unit/test_new_api_endpoints.py`.

### Risk analysis (newly wired; was 501)
- `POST /api/v1/risk/var/calculate`. Real `VaREngine`.
- Methods: HISTORICAL, PARAMETRIC, PARAMETRIC_EWMA, MONTE_CARLO,
  CORNISH_FISHER, EXTREME_VALUE (EVT/GPD). VaR + Expected Shortfall.
- **≥30 observations required; no fabricated returns; 422 on insufficient data.**
  No async job pipeline; returns synchronously; does **not** persist a
  `var_results` row. `GET /risk/var/results*` still reads stored (empty) tables.
- `POST /risk/stress-tests` remains **501** (not implemented); `StressTestingEngine`
  library exists but its stress mapping is simplified (applies DEFAULT shock to
  all weighted assets) and is **not** API-wired.
- UI: **+ Risk** panel.
- Tests: `tests/unit/test_new_api_endpoints.py`.

## 2. Data sources

Adapters (`erin.market_intel.adapters`): **yfinance** (delayed; free;
not exchange-authoritative; `is_realtime=false`), **Polygon** (NEW adapter;
`PolygonProvider`; requires `POLYGON_API_KEY`; honest errors; not marked
real-time; streaming not implemented), **FRED** (macro; `FRED_API_KEY`),
**Alpha Vantage**, **SEC EDGAR**, **OpenBB**. apps/api uses `yfinance` directly
for quotes/history. **No licensed feed. No fabricated market data. Unknown =
null.** Symbol coverage depends on provider + your keys; not verified here.

### Polygon adapter (new)
`packages/market-intel/src/erin/market_intel/adapters/polygon.py`. Real HTTP
(httpx). `ProviderId.POLYGON` already existed. No key → `ProviderNotConfigured`.
HTTP/API error → `ProviderError`. No price → omitted. `todaysChangePerc` is
**not** mistaken for price. `get_calendar` → `NotImplementedError`.
Tests (mock transport, no network): `tests/unit/test_polygon_adapter.py`.

### Crypto (new) — real-time + paper
`packages/market-intel/src/erin/market_intel/crypto/`. **Binance public** (no key
for market data). No fabricated ticks; network error → `CryptoFeedError`/503.
- `GET /api/v1/crypto/ticker/{symbol}` — real-time 24h ticker.
- `GET /api/v1/crypto/klines/{symbol}?interval=&limit=` — OHLCV.
- `WS /api/v1/crypto/stream?symbols=BTCUSDT,ETHUSDT&token=<JWT access>` —
  real-time fan-out of exchange `@ticker` events. Auth: valid access JWT.
- Symbol normalization (BTC/USDT → BTCUSDT; etc.).
- `BinanceCryptoProvider` (MarketDataProvider-shaped). `ProviderId.BINANCE` added.
- `CryptoStream` fan-out + reconnect.
Tests (no network; parse + mock): `tests/unit/test_crypto_binance.py`.
UI: **+ Crypto** panel; **+ Data Sources** panel.

## 2b. Quantitative finance (new `/api/v1/quant/*` + `+ Quant` panel)

`erin.market_intel.quant` + `erin.market_intel.derivatives` were largely **not API-wired**; now exposed:
- `POST /api/v1/quant/monte-carlo` — `MonteCarloEngine` (GBM + jump/Heston/SABR/CIR/Vasicek; Sobol/antithetic); terminal-price/return percentiles; `seed` reproducible; **simulation, not prediction**; optional sample paths.
- `POST /api/v1/quant/options/price` — **BSM** + **Binomial(CRR)** + **MC European**; **Greeks**; `implied_vol` solve; call/put; `T`,`r`,`q`,`sigma`. **Model price, not a quote.**
- `POST /api/v1/quant/factor-model` — `FactorModelEngine` **OLS/WLS/ROBUST**; CAPM/FF-style custom factors; alpha/beta/t-stats/p-values/R²; supplied data.
- `POST /api/v1/quant/options/exotic` — MC **Asian / Barrier / American(LSM) / European**; std_error + 95% CI.
- `POST /api/v1/quant/factor-model/pca` — `PCAFactorModel` (SVD); components + explained variance.
- `POST /api/v1/quant/var/component` — `VaREngine.calculate_component_var`; component + marginal VaR.
- `POST /api/v1/quant/var/backtest` — `VaREngine.run_backtest`; Kupiec + Christoffersen + Basel zone.
- `POST /api/v1/quant/stress-test` — `StressTestingEngine`; scenarios; **simplified DEFAULT shock; not asset-class aware**.
- `POST /api/v1/quant/distribution/fit`, `GET /api/v1/quant/distributions` — `DistributionEngine` MLE fit (NORMAL/LOG_NORMAL/STUDENT_T/...); AIC/BIC/KS.
- `GET /api/v1/derivatives/options/{figi}/price` — **was 501**; prices a **stored** option (BSM/Binomial) using caller `spot/rate/vol/dividend_yield`; 404 if not stored; no fabricated terms.
- `+ Quant` panel (Monte Carlo / Options / Factor model). **Not investment advice; no market data injected.**
- (Existing `OptimizationEngine`, `VaREngine`, `StressTestingEngine` lib; `/risk/stress-tests` still 501.)
Tests: `tests/unit/test_quant_api.py`, `tests/unit/test_quant_extended.py`. `+ Quant` has Monte Carlo/Options/Factor/**Risk-Extra** tabs.
Bugfixes: `MonteCarloEngine.price_american_option` boolean-mask `and/or`→`&/|`; VaR backtest `numpy.bool_`→`bool`; binomial returns `(price, greeks)`. `packages/quant-finance` remains empty scaffolding; quant lives in `erin.market_intel.quant`.

## 2c. 30 quantitative features (`/api/v1/quant/*`, `quant_features.py`)

All compute on caller-supplied data; no fabricated data; 422 on insufficient/invalid; not investment advice.
1 returns · 2 rolling-vol · 3 EWMA-vol · 4 GARCH(1,1) · 5 realized-vol · 6 Sharpe · 7 Sortino · 8 Calmar · 9 Omega · 10 drawdown · 11 tail-risk(CVaR) · 12 beta · 13 alpha · 14 CAPM · 15 tracking-error · 16 information-ratio · 17 correlation · 18 covariance · 19 portfolio-metrics · 20 efficient-frontier · 21 Kelly · 22 bond-price · 23 bond-YTM · 24 bond-analytics(duration/convexity/DV01) · 25 rolling-factor-model · 26 linear-regression · 27 ADF stationarity · 28 vectorized backtest · 29 rebalance · 30 Hurst exponent.
Tests `tests/unit/test_quant_features.py`. (Combined with §2b `/quant/*`; total `/api/v1/quant/*`.)

## 3. AI integration

### LLM providers (new)
`erin.ai_intelligence.llm`. `OpenAIProvider`, `GeminiProvider`, `GroqProvider`
(OpenAI-compatible), `LLMRegistry`.
- Keys from env: `OPENAI_API_KEY`, `GEMINI_API_KEY`/`GOOGLE_API_KEY`,
  `GROQ_API_KEY`. **No key → `LLMNotConfigured`; no fabricated completion.**
- Provider HTTP/API error → `LLMProviderError`. **Keys never logged/returned.**
- Model is passed through; **no invented model catalog**; depends on your account.
- `GET /api/v1/ai/providers` lists provider + `configured` only.
`POST /api/v1/ai/chat`. `/api/v1/ai/*` 501 endpoints remain.

### Investor-style agents (new)
`erin.ai_intelligence.investors`. `InvestorAgent`. Built-in styles:
**warren-buffett** (value/moat/owner-earnings/margin-of-safety), benjamin-graham,
charlie-munger, peter-lynch, george-soros, ray-dalio, john-bogle, cathie-wood.
- `GET /api/v1/ai/agents`, `GET /api/v1/ai/agents/{id}`,
  `POST /api/v1/ai/agents/{id}/analyze`.
- **Emulates a public investing STYLE; NOT the real person; NOT affiliated/
  endorsed; output is research, NOT investment advice; not verified.**
- **No data invented:** system prompt forbids using numbers not provided;
  caller passes explicit `context`; missing data → "data not provided".
  Agents never execute trades.
Tests (no network; mocked LLM): `tests/unit/test_llm_providers.py`,
`tests/unit/test_trading_and_ai_api.py`.
UI: **+ AI Agents** panel.
- Existing `erin.ai_intelligence` (agents/orchestrator/RAG/tools) remains
  **experimental**; `/api/v1/ai/rag/query`, `/tools/execute`, `/reports/generate`
  remain 501.

## 4. Trading — paper + real-time crypto; live is gated

### Paper trading engine (real `PaperTradingEngine`, bugfix)
`erin.market_intel.trading.paper_trading`. **Simulated execution on REAL data.**
- `POST /api/v1/trading/paper/accounts`, `GET .../paper/accounts/{id}`,
  `POST .../orders`, `DELETE .../orders/{order_id}`, `POST .../market`,
  `GET .../positions`, `GET .../orders`, `GET .../performance`, `POST .../reset`.
- Commission + slippage + min-commission; risk limits; `use_real_time_data=True`
  so the engine's **fabricated random-walk `SimulatedMarket` is NOT used** for
  this API. **Prices come from real inputs/feeds; PnL reflects only real
  prices; no fabricated fills.** In-memory accounts (not persisted). **PAPER
  ONLY. No live orders.**
- **Bugfix:** `PaperTradingEngine.start()` called `asyncio.create_task(
  self._order_worker())` but `_order_worker` was **not defined** → `start()`
  raised `AttributeError`. Added `_order_worker`. Regression test:
  `tests/unit/test_paper_trading_worker.py`.
UI: **+ Crypto** panel (paper) + paper endpoints.

### Real-time data vs real-time trading (honesty)
- Real-time **market data** for crypto: **yes** (Binance streams). Equities:
  **delayed**, not real-time.
- Real-time **execution** (real money): see live gating below. The phrase
  "real-time trading" is satisfied for **crypto data** + **paper** + an
  **untested, gated live** path; it is **not** a verified live-trading product.

### Live order routing (gated, OFF BY DEFAULT, UNTESTED)
`erin.market_intel.crypto.live.BinanceLiveBroker`. `POST /api/v1/trading/live/order`.
**Real money. Not UI-wired. Not tested against a real exchange. NOT verified.**
Refuses unless **all** hold: per-call `confirm=true`, `ERIN_ENABLE_LIVE_TRADING=true`,
`BINANCE_API_KEY`, `BINANCE_API_SECRET`, `enable_live`, AND per-call confirm.
Keys from server env only (never body/logs/returned). HMAC-SHA256 signed.
**Use a restricted exchange key. Prefer paper. Real losses possible. No guarantee.**

## 5. Responsive native desktop

Tauri 2 shell (`apps/desktop/src-tauri`) + responsive React panel grid
(drag/resize; `hidden md:*` responsive controls; dark/light). New panels:
**+ DCF, + Optimize, + Risk, + Crypto, + AI Agents, + Data Sources.**
`pnpm typecheck`, `pnpm test`, `pnpm build`, `pnpm tauri build` (Rust + system
deps for native bundle; web build verified here). **Not marketing-ready.**

## What is still NOT implemented (honest)

Real-time **equity** quotes; licensed IDX/OJK/BI/BPS; corporate actions; adjusted
data reconciliation; full curve bootstrapping; key-rate-duration;
`POST /risk/stress-tests`; `/derivatives/*` live; `POST /valuation/runs`;
AI `/rag/query`,`/tools/execute`,`/reports/generate`; **verified** live trading;
persistence of paper accounts; frontend tests for new panels. Unimplemented
endpoints return honest `501`, not fake success. **No fabricated market data.**
