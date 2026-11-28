# Financial Methodology (actual, verified)

**Rule:** no AI numeric source. Deterministic `Decimal`. Missing explicit. Invalid rejected. Not financial advice. Root `FINANCIAL_METHODOLOGY.md` + `FINANCIAL_MODEL_VALIDATION.md` are broader but **not all claims verified**; this doc states what is **implemented + tested here**.

## Valuation — IMPLEMENTED_VERIFIED

**`DCFEngine.run_dcf` (FCFF), `Decimal(28)`.**
- Inputs (caller-supplied; **no market data injected**): `revenue_year_0`,`revenue_growth_years`,`terminal_growth`,`ebitda_margin`,`depreciation_pct_revenue`,`capex_pct_revenue`,`nwc_pct_revenue`,`tax_rate`,`wacc`,`net_debt`,`cash`,`shares_outstanding`,`terminal_method`(`gordon`|`exit_multiple`),`exit_multiple`.
- `FCFF = NOPAT + Depreciation - Capex - ΔNWC`; `NOPAT=(EBITDA-Dep)*(1-tax)`. **No clamp negative FCFF.** `EBITDA=revenue*margin`.
- Revenue compounds per-year growth. Discount `(1+wacc)^t`. Terminal: **Gordon `TV=FCF_T*(1+g)/(wacc-g)`, applied once; `wacc>g` else `ValueError`.** Exit-multiple `TV=EBITDA_T*multiple`. `PV(TV)=(1+wacc)^N`. `EV=ΣPV(FCF)+PV(TV)`.
- **Equity `EV - net_debt`; `net_debt=debt-cash`; cash NOT added back; `cash` retained for caller; no double-count.** `value_per_share=EV.../shares`; `shares>0`. (Fixes prior `(1+g)` double, `net_debt`+cash double, FCFF clamp.)
- **Golden test `tests/unit/test_dcf_correctness.py`.** API `POST /api/v1/valuation/dcf` exact decimal-strings + `422`. `POST /valuation/runs` honest `501`.
- **Not implemented:** multi-stage WACC, stub, mid-year, ΔNWC timing, terminal reinvestment, scenario/sensitivity execution, FCFE full, **Residual Income**, currency mixing checks (caller must keep currency consistent), non-operating assets. `cash` field unused in EV. **`DCF_FCFE`/`SOTP` not fully tested.**

**WACC `WACCCalculator`/`DCFEngine.calculate_wacc`:** CAPM `r_e=r_f+β·ERP`; `K_d(1-t)`; weights `D/(D+E)`,`E/(D+E)`; `equity_weight+debt_weight`. Build-up. **Not wired API; not golden-tested.** No term-structure. 

**DDM `DDMEngine`:** Gordon `D1/(r-g)`,`r>g`; H-model; two-stage. `not all([...])` rejects `g=0`. **Not golden-tested.**

**Comps `ComparableAnalysis`, `PrecedentTransactions`, `SumOfTheParts`:** median/mean/min/max; apply multiple. **`PrecedentTransactions` not robustly typed; not golden-tested.** **SOTP** ownership + after-tax overhead. **Not API.**

## Financial ratios — IMPLEMENTED_UNVERIFIED

`market_intel.fundamental.ratio_engine` (liquidity/profitability/efficiency/leverage/valuation/growth/cash-quality/dividend). **No API; no golden tests; no provenance; no incompatible-definition guard. No Indonesian banking (NIM/NPL/CAR/LDR/CASA/cost-to-income).**

## Fixed income — IMPLEMENTED_VERIFIED (fixes) / partial

`BondPricer` `Decimal`. `price_from_yield` discount periodic; accrued actual; clean/dirty. `yield_from_price` brentq [-.5,5], **raises, no silent 0**. Macaulay/Modified `duration`,`convexity`,**`dv01`(settlement honored)**. **`key_rate_duration` `NotImplementedError`.** Day-count `Bond.year_fraction` canonical (ACT/360,ACT/365,30/360,30E/360,ACT/ACT simplified 365.25; **not full ISDA**); `_year_fraction` delegates. **Not full curve bootstrapping; no holiday calendar; `GET /bonds/{figi}/analytics` `501`.** `YieldCurveBuilder` LINEAR real; **NELSON_SIEGEL/SVENSSON/CUBIC_SPLINE `NotImplementedError`; no fabricated curve; `test_yield_curve_honest`.** Not golden-tested vs independent reference. **`bond_pricing.create_bond_pricer` re-export fixed.**

## Portfolio accounting — IMPLEMENTED_VERIFIED (ledger) / partial

`market_intel.portfolio.domain.Portfolio`: BUY `-=gross+commission+fees` once; SELL `+=gross-commission-fees`; positions reconcile. **`tests/unit/test_portfolio_ledger.py`.** `ExecutionSimulator` tested. **Not enforced at API `/portfolios`; no corporate actions; no dividends/taxes full; no FX; no reconciliation to ledger API.**

## Corporate actions — NOT_IMPLEMENTED

No adjusted/unadjusted correctness in data; `adjusted_quotes` factor=1; no split/dividend/rights/bonus/consolidation/merger/delisting adjustments; no artificial-return test on real data. **LIM-DATA-004.** `adjustment` only inverts `adjustment_factor` on price if present; not generating adjustments.

## Numerical integrity

`Decimal(28)`; explicit rounding NOT fully policy-set; `Decimal(str(...))`; `422` invalid; **`VaR` `to_dict` `float`**; ratio engine not golden-tested. DCF `wacc>g`,`shares>0`,`exit_multiple>0`,non-empty. 

## What is NOT claimed

No real-time; no licensed data; no Indonesian-specific accounting; no regulatory/IFRS-vs-local normalization; no independent third-party reference verification; **not production financial advice.**
