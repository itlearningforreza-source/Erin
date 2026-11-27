# FINANCIAL_MODEL_VALIDATION.md

**Honest:** real math classes exist in `packages/market-intel`; **no independently verified golden tests were run here; no QuantLib cross-check executed; NOT model-validated.** Do not claim regulatory model validation. See `FINANCIAL_METHODOLOGY.md`. 

## Ratio Engine (`fundamental/ratio_engine.py`)
- Profitability (GM/EBITDA/EBIT/Net/ROA/ROE/ROIC), liquidity (CR/QR/CR), leverage (D/E/NetDebtEBITDA/IntCov), efficiency (AT/InvT/DSO/DPO/CCC), DuPont, Altman Z, Piotroski F. 
- **Gaps:** valuation ratios empty/`value=None` (no P/E,P/B,EV/EBITDA,EV/EBIT,EV/Sales,FCF yield,DivYield); growth empty; no unit/currency consistency; `if x` drops `0`; no golden tests. Formula/unit/edge documented in `FINANCIAL_METHODOLOGY` but not test-verified. apps/api `FinancialRatio`. 

## Valuation (`valuation/engine.py`)
- `DCFEngine` FCFF + `WACCCalculator` + `DDMEngine` (Gordon/H-model/2-stage) + `ComparableAnalysis` + `PrecedentTransactions` + `SumOfTheParts`. 
- **Bugs (not applied):** `max(fcff,0)`; `terminal_ebitda=growth*margin*revenue`; `EV-net_debt+cash`; net_debt/cash semantics; no FX; **`DCF_FCFE` not implemented; Residual Income not implemented; no scenario valuation persistence; no asset-based; no bank/insurer DCF; no golden; apps/api `501/PENDING`.** 
- **Governance (Part 5.4) not satisfied:** valuation date/statement date/share count/net debt/currency/assumptions/methodology/sources/model version/sensitivity/limitations + intrinsic vs analyst judgment not always emitted; apps/api `PENDING`. 

## Quant (`quant/*`)
- `FactorModelEngine` CAPM/FF3/FF5/Carhart/Barra(**NOT official Barra**)/PCA/OLS/WLS/robust/rolling/panel + `PCAFactorModel` + `FactorMimickingPortfolio`; **no bundled factor data; schema mismatch; not golden.** 
- `OptimizationEngine` mean-var/min-var/max-sharpe/risk-parity/HRP/Black-Litterman/long-only/turnover/liquidity/sector/position; **252; `_cvar` nan; no out-of-sample vs naive; not golden; `ai/tools` synthetic.** 
- `MonteCarloEngine` GBM/jump/Heston/CIR/Vasicek/SABR + correlated + historical bootstrap? + Sobol + antithetic + seed; **seed optional; convergence not always; `ai/tools` unseeded; no regime-aware validated.** 
- `distributions.py`. 

## Risk (`risk/var_engine.py`,`application/risk_service.py`)
- Historical/Parametric/EWMA/Cornish-Fisher/Monte-Carlo/EVT VaR + Expected Shortfall + max drawdown + `StressTestingEngine` hardcoded + `run_backtest` **Kupiec + Christoffersen**; **not claim regulatory validation; no ES validation here; no FX; apps/api `PENDING/501`; `market_intel.api` hardcoded; results not scoped; no golden VaR/ES.** 

## Fixed income (`fixed_income/*`)
- `BondPricer` cashflows/clean/dirty/accrued/YTM/current yield/Macaulay/modified duration/convexity/DV01/key-rate + `DayCountConvention`; **`clean` ignored in `yield_from_price`; `except→Decimal(0)`; `YieldCurveBuilder` fabricated dummy `0.04+0.002t`; no real bootstrap; apps/api `501`; no spread; no scenario; no Indonesian bonds verified; no golden.** 

## Derivatives (`derivatives/*`)
- `BlackScholesMerton` European + Greeks + implied vol + put-call parity(notion); `BinomialTree` American; `MonteCarloPricer` (asian/barrier/lookback); `VolatilitySurface` SVI; **`d1→0.0`; `implied_vol→0`; `except→0`; apps/api `501`; no live tradable without licensed data; no golden BSM/Greeks.** 

## Portfolio (`portfolio/domain.py`, apps/api, `trading/*`)
- Positions/cash/transactions/dividends?/fees/taxes/corporate-actions?/FX?/realized/unrealized/benchmark? ... **`cash+=net_amount` on BUY; no FX; shorts; `get_realized_pnl`; not persisted; IDOR; no golden.** Backtest **`ExecutionSimulator`/`record_trade`/slippage/`min_commission`/`allow_short`/`PaperTrading`...; Part 9 controls not all; no walk-forward/purged/no-lookahead/survivorship verified; `PENDING`.** 

## Macro / News
Not model-validated; `macro` calendar `FRED` sample **fabricated**; `macro news` regex NLP; no AS-OF/revision/actual-vs-forecast verified; no event study validated; `news-intel` empty. 

## Indonesia
No Indonesian financial-model validation; IDR not applied; no market rules; no sector models. 

## AI-generated numbers
**AI must not invent financial numbers.** Currently `ai/tools` returns `100.0`, synthetic VaR/optimizer, `_mock_generate`, `confidence=.85`, `citations=[]`. **Not compliant.** apps/api `/ai` no-op/`501`. 

## Verdict
**NOT model-validated.** Real code ≠ verified correct. Need financial golden tests with independently verified references + QuantLib/published examples (Part 18) + fix TF-006..TF-009. 
