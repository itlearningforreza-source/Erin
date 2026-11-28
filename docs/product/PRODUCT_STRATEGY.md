# Product Strategy (actual vs hypothesis)

**Reality check:** ERIN is **EXPERIMENTAL/ALPHA**. Many advertised features are `501`/empty; no licensed data; no real-time; no payments/authz tiers; no validated demand. Root `PRD`,`PROJECT_CHARTER`,`IMPLEMENTATION_ROADMAP`,`BUSINESS_GAP_ANALYSIS`,`DECISIONS` are **hypotheses**, not evidence.

## Target market (master §16; hypothesis, not validated)

**Primary:** Indonesian serious retail investors, independent analysts, finance researchers. **Secondary:** finance students, small research teams, educators. **Indonesia-first is the goal but NOT realized in data** (no IDX/OJK/BI/BPS licensed feed; no IDX instrument seed; no Indonesian financial normalization; `CurrencyCode` had no IDR-only but is open; `IDR` supported).

## What actually works today

- Local FastAPI app + SQLite/DuckDB; auth; instrument search; quotes (delayed yfinance, honest nulls); history (honest adjusted/unadjusted, `1d`); **real DCF**; honest `501`s; portfolio ledger library; tested `erin.market_intel` engines. 

## What does NOT work / not proven

No real-time; no licensed data; no corporate actions; no RAG/searched citations; no LLM; no risk API; no fixed-income analytics API; no screener UI; no watchlists UI proof; **`pages/` empty; no frontend tests;** no E2E. 

## Tier hypothesis (NOT implemented)

Community/Plus/Research/Professional tiers, pricing, usage limits, commercial data licensing, team collaboration — **all NOT implemented; no revenue model; no cost analysis.** 

## Required before commercial (master §16)

Data licensing cost, API cost, AI inference, infra, support, gross margin, CAC, retention, willingness-to-pay. **Not calculated.** No unlimited-data promise. 

## Honest positioning

Do not market as Bloomberg-equivalent or production. "Local research-grade scaffold with deterministic, tested financial engines and honest data labeling; data/limitations explicit."
