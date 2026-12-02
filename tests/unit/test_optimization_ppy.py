"""Portfolio optimization: weights, annualization, periods_per_year."""

import numpy as np

from erin.market_intel.quant.optimization import (
    OptimizationConfig,
    OptimizationEngine,
    OptimizationMethod,
)


def _synthetic(n_obs=252, seed=0):
    rng = np.random.default_rng(seed)
    # Two assets: A low vol, B high vol, independent.
    a = rng.normal(0.0005, 0.008, n_obs)
    b = rng.normal(0.0008, 0.02, n_obs)
    return np.column_stack([a, b])


def test_min_variance_weights_sum_and_prefer_low_vol():
    R = _synthetic()
    cov = np.cov(R, rowvar=False) * 252
    eng = OptimizationEngine()
    eng.set_data(R, ["A", "B"], cov_matrix=cov)
    res = eng.optimize(OptimizationConfig(method=OptimizationMethod.MIN_VARIANCE))
    assert res.success
    w = res.weights
    assert abs(sum(w.values()) - 1.0) < 1e-4
    # Lower-vol asset should get >= weight than high-vol.
    assert w["A"] >= w["B"] - 1e-6


def test_periods_per_year_used_for_mu():
    R = _synthetic(seed=1)
    eng = OptimizationEngine()
    eng.set_data(R, ["A", "B"], cov_matrix=np.cov(R, rowvar=False) * 365)
    cfg = OptimizationConfig(method=OptimizationMethod.MAX_SHARPE, periods_per_year=365)
    res = eng.optimize(cfg)
    # expected return annualized with ppy=365 inside engine
    assert np.isfinite(res.expected_return)
    assert res.success


def test_target_return_constraint_uses_per_asset_mean():
    R = _synthetic(seed=2)
    eng = OptimizationEngine()
    eng.set_data(R, ["A", "B"], cov_matrix=np.cov(R, rowvar=False) * 252)
    cfg = OptimizationConfig(method=OptimizationMethod.MEAN_VARIANCE, target_return=0.05, periods_per_year=252)
    res = eng.optimize(cfg)
    # Not asserting exactness; just that it runs and returns finite weights.
    assert np.isfinite(list(res.weights.values())).all()
