# BUSINESS_GAP_ANALYSIS.md

Honest positioning: **Indonesia-first investment intelligence platform (pre-alpha)**, NOT "Bloomberg-equivalent" / institutional-ready. No revenue/pricing claims (Part 17: "Do not set prices based on guesses"). No regulatory compliance.

## Product layers (target, not current)
- **Community:** basic info, watchlists, basic charting, education. **Currently:** served app `erin.api.main` has watchlists + quotes + seeded instruments + a desktop `CommandBar/WatchlistPanel/ScreenerPanel`; **chart panel removed dangling; no real-time; no fabricated data; frontend tests absent.** Not verified end-user.
- **Research:** fundamentals, valuation, historical datasets, portfolio analytics, reports, macro. **Currently:** real math classes exist in `market-intel` but **API `501/PENDING`, not persisted, not wired, no golden tests, no provenance/AS-OF, no real reports.** 
- **Professional:** advanced workflows, quant, risk, teams, licensed data, API. **Currently:** `quant-*`/`risk` real but **not exposed; `market_intel.api` is a mock; no teams; no licensed feeds; no API SLA; no auth hardening; no `Dockerfile`.**

## Indonesia-first gap (Part 4) — **major**
- `CurrencyCode.IDR`, `document_pipeline` IDR unit strings, `_detect_unit`, seeded `IDX/BEI`... BUT **no real BEI/IDX/OJK/Bank-Indonesia/BPS/Kemenkeu authorized adapter; `api.idx.co.id` `OPEN_DATA realtime` UNVERIFIED + likely unauthorized; no `ProviderId.IDX/BEI/OJK/BI/BPS`; no IDR FX; no IDR `unit_scale`; no Indonesian trading calendar/rules (sessions/boards/lot/tick/price-limits/suspension/auction/settlement/fees/taxes/versioned effective-dated); no corporate-action engine; no IDX financial statement semantics; no sector-specific (banking NIM/NPL/CASA/CAR/LDR, consumer, mining, telecom, property) intelligence; no Indonesian provenance.** 

## Data-licensing gap (Part 13/14 + 3.1)
- `yfinance` **unofficial scraping**, repo `KNOWN_LIMITATIONS` admits; no verified commercial-use/redistribution/caching/retention for any provider; `IDX/BI/BPS OPEN_DATA` no evidence; `DATA_LICENSE_REGISTER.md` partial; no per-output license; no quality; no review date; `macro`/`news` scraping stubs + `feedparser`; no copyrighted-full-article guard; no `FREDEconomicCalendarProvider` removal of fabricated events. 

## What IS preserved / differentiator (not overclaiming)
- Deterministic financial-math classes (no AI inventing numbers in *engine*; AI tools currently **do** invent — fixing); Indonesia `document_pipeline` unit keywords + `CurrencyCode.IDR`; `data-core` provenance/reconciliation/quarantine + `Source.licensing`; honest `orders` 501 + `market_intel.api` not served; no secrets in git; `SECRET_KEY` hardened; `tests` green; not Bloomberg-branded; MIT.

## Financial model for paid features
Not built; no pricing; no evidence. Required data-provider cost, AI inference, infra, storage, support, dev, licensing, CAC, gross margin, churn, retention, paid conversion, commercial-use evaluation. 

## Competitive advantage
**Not yet measurable.** Premise "verified calculations + honest data + Indonesia-first" vs generic dashboards/open-source terminals **not yet substantiated by tests/evidence.** 

## Remaining
See `UPDATED_ROADMAP.md`, `KNOWN_LIMITATIONS.md`. No fake completion %.
