# Data Flow (actual)

## Market data

```
provider (yfinance today; optional OpenBB; FRED/AlphaVantage/SEC EDGAR adapters exist)
  → (apps/api currently calls yfinance DIRECTLY, bypassing erin.market_intel.adapters)
  → SQLite `instruments` (master) + DuckDB `raw_quotes`/`normalized_quotes`/`adjusted_quotes` (ingestion via erin.data_infra; not app-triggered)
  → GET /api/v1/quotes (live yfinance + nulls + provider_errors)
  → GET /api/v1/quotes/{figi}/history (DuckDB adjusted_quotes; `adjustment` honored; `interval=1d` only; inverse-factor on price when `none`; `applied_adjustment`+`source`+`warnings`; yfinance fallback disclosed `source:"yfinance_fallback"`, `adjustment not applied`)
```

- **adjusted_quotes shipped rows:** `adjustment_type='none'`,`adjustment_factor=1.0`; **no corporate-action adjustment applied; no separate unadjusted OHLC table; LIM-DATA-004.**
- **raw vs normalized separation:** `raw_quotes`,`normalized_quotes`,`adjusted_quotes` tables exist; `apps/api` reads `adjusted_quotes`; not full pipeline proof.
- **provenance:** `source`,`timestamp`,`provider_timestamp`,`ingestion_timestamp`,`source_timestamp`,`quality_score` in DuckDB; **not surfaced in API; no license field; no raw-data hash in API.**
- **errors:** never silently swallowed post-fix; `provider_errors`/`warnings`; `source:"unavailable"`.

## Fundamentals

`/companies`,`/fixed-income`,`market_intel.fundamental.*` ← SQLite; **no normalization of quarterly/YTD/annual/TTM; no restatement; no Indonesian schema.** Not verified live.

## Valuation

caller inputs (explicit Decimals; **no market data injected**) → `DCFEngine.run_dcf` → exact decimal-string outputs + provenance note. `POST /valuation/dcf`. `/valuation/runs` honest `501`. No AI numeric source.

## Risk / portfolio

`portfolios`+`positions`+`transactions` (SQLite) + `market_intel.portfolio.domain.Portfolio` ledger (tested); **not reconciled at API**; `VaREngine` needs returns; **not app-wired**; `/risk/var/calculate` honest `501`. `var_models`/`var_results` tables.

## AI

`erin.ai_intelligence` + `market_intel.ai` + `erin.data_core.document_pipeline` → **not app-wired; no LLM; no RAG; no citation verification; `/ai/*` `501`.** Untrusted docs must not inject tools (not exposed).

## Macro

`macro_observations`(DuckDB) + `market_intel.macro`; **not app-wired; no revision API; no provider verified.**

## Ingestion (separate, not app-triggered)

`erin.data_infra.ingestion.pipeline/scheduler` → quality.validator → storage; `scripts/*`; **not verified against live providers; no orchestration limits enforced.**
