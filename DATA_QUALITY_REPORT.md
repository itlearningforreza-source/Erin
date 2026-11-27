# DATA_QUALITY_REPORT.md

Honest data-quality assessment. **No claim that data is currently accurate, complete, or licensed.** Evidence = source inspection + `data-core` `DataIntegrityEngine` + served-app behavior. No provider was called with credentials; no secrets.

## What exists
- `data-core/integrity.py` `FinancialDataValidator` (schema, numeric, negative-price (**dedup fixed**), OHLC consistency, `IssueType`, `QualitySeverity`, `QualityIssue`); `CrossProviderReconciler` `_compute_reconciliation` (median `consensus_method`, `discrepancy_pct`, `is_discrepant`, `providers_agree`, **`consensus_value=float`**, `threshold`; **never averages conflicts silently; quarantines unresolved**); `QuarantineManager` (`quarantine`, `review`, `release` (**delete fixed**), `get_*`); `DataQualityReport`. `data-infra/quality/validator`. `apps/api` `data_quality_reports` + **Data Health Center** `/api/v1/admin/health/data/*`. 
- Missing-value / duplicate / outlier / schema / currency / unit / timestamp / stale / historical / reconciliation / corporate-action-validation / cross-sectional **concepts referenced**; `data-core` `_compute_record_hash`, `_deduplicate_records`, watermark. 

## Problems (honest)
- **No independently verified data quality run.** `apps/api` seeded `data_quality_reports`; no measured precision/completeness on real feeds. 
- **No provenance completeness measurement.** `source`/`timestamp`/`adjustment`/`currency` present but **not always populated honestly**; `source=MOCK`/`unavailable`; `FIGI_`; `bid=ask=last`; `datetime.utcnow()` vs data time; `adjusted_quotes` always read; `Bar.adjustment` ignored; **no per-record license/quality/version/AS-OF; no transformation history; no corporate-action application; no `unit_scale`; `float` vs `Decimal`.**
- **No bitemporal/AS-OF.** `as_of_date` label only; no restatement versioning applied; `is_restated` not filtered; no `filing_date<=as_of`.
- **Provider reconciliation not run end-to-end; `CrossProviderReconciler` `consensus_value` type fixed but no real multi-provider feeds; no source-priority production.**
- **Served market data** `yfinance` + DB `adjusted_quotes`; `currency=USD`; `volume=0`; `last=None`; no `MOCK` in served app but `unavailable`. 
- **Indonesian data not verified.** IDX/OJK/BI/BPS not real adapters; no IDR semantics validated; `document_pipeline` unit detection not scaling. 
- **`FRED` sample calendar fabricated; `FREDEconomicCalendarProvider`** + `macro` no real macro; `InvestingCom/ForexFactory→[]`. 
- **`erin.market_intel.api` hardcoded `MOCK`** (not served; `orders` honest-fixed). 
- **`FinancialStatementsService` doesn't persist;** no verified statement quality. 
- `KNOWN_LIMITATIONS.md` admits `LIM-DATA-*`. 

## `data-core` bugs found & (some) fixed
`HttpUrl` isinstance; `SourceConfiguration.base_url`; `sources` INSERT 39→38 + explicit cols; `UPDATE` bindings (`record_fetch_result`/`verify_source`); `OperationalStatus`; `_fetch_kemenkeu`; `_parse_excel` close; `_detect_unit` `'m'/'t'`; Indonesian number; `_identify_concept` canonical cash; negative-price dedup; `consensus_value`; `providers_agree`; `QuarantineManager.release`. (See TECHNICAL_FINDINGS TF-001/TF-013/TF-017.) 

## Quality score
**No quality score asserted.** "high quality must not conceal missing critical data." Not measured. 

## Not claimed
Accurate data; complete provenance; no missing values; no duplicates; no outliers; no stale; reconciled; corporate-action-adjusted; Indonesia-correct; licensed. **Not production data.** 
