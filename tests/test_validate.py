"""Checks for engine.validate and engine.optimize."""

import numpy as np
import pytest

from engine.objective import EvalSpec
from engine.optimize import SearchSpec, optimize_robust
from engine.validate import (
    baseline_portfolios, breakeven_years, equivalence_set, pbo_cscv,
    project_to_space, round_portfolio, switch_cost,
)
from engine.worlds import World


def test_project_to_space():
    lo, hi = np.zeros(4), np.full(4, 0.3)
    x = project_to_space(np.array([0.7, 0.1, 0.1, 0.1]), lo, hi)
    np.testing.assert_allclose(x.sum(), 1.0, atol=1e-9)
    assert np.all(x <= hi + 1e-12) and np.all(x >= lo - 1e-12)
    feasible = np.array([0.3, 0.3, 0.2, 0.2])
    np.testing.assert_allclose(project_to_space(feasible, lo, hi), feasible, atol=1e-9)


def test_baselines_are_feasible():
    R = np.random.default_rng(0).normal(0, [0.01, 0.02, 0.04, 0.08], size=(100, 4))
    lo, hi = np.zeros(4), np.full(4, 0.4)
    b = baseline_portfolios(R, lo, hi)
    np.testing.assert_allclose(b["1/N"], 0.25)
    iv = b["inverse-vol"]
    np.testing.assert_allclose(iv.sum(), 1.0, atol=1e-9)
    assert iv.max() <= 0.4 + 1e-12 and np.all(np.diff(iv) <= 1e-12)   # lower vol, higher weight


def test_round_portfolio():
    lo, hi = np.zeros(5), np.full(5, 0.5)
    r = round_portfolio(np.array([0.333, 0.333, 0.3245, 0.0095, 0.0]), lo, hi)
    np.testing.assert_allclose(r.sum(), 1.0)
    np.testing.assert_allclose(r * 100, np.round(r * 100))
    assert r[3] == 0.0 and r[4] == 0.0


def test_round_portfolio_readmits_when_caps_cannot_reach_one():
    lo, hi = np.zeros(8), np.full(8, 0.3)
    w = np.array([0.3, 0.3, 0.3, 0.0199, 0.0199, 0.0199, 0.0199, 0.0204])
    r = round_portfolio(w, lo, hi)
    np.testing.assert_allclose(r.sum(), 1.0)
    assert np.all(r <= 0.3 + 1e-12)
    assert (r > 0).sum() >= 4


def test_equivalence_set_uses_mean_not_win_probability():
    rng = np.random.default_rng(0)
    steady = 0.05 + rng.normal(0, 0.001, 200)
    close = steady - 0.0005
    volatile = 0.03 + rng.normal(0, 0.03, 200)      # sometimes wins, much worse on average
    best, p, mask = equivalence_set(np.column_stack([steady, close, volatile]), tolerance=0.001)
    assert best == 0
    assert mask.tolist() == [True, True, False]
    assert p[2] > 0.1        # the old P(>= best) rule would have let it in


def test_pbo_detects_signal_and_noise():
    # Pure noise: selection is a coin flip. One dataset's PBO is itself noisy
    # (sd ~0.18), so average over datasets.
    pbos = [pbo_cscv(np.random.default_rng(s).normal(0.005, 0.04, size=(240, 30)),
                     lambda m: m.mean(axis=0), n_chunks=8)[0] for s in range(40)]
    assert 0.4 < np.mean(pbos) < 0.7
    noise = np.random.default_rng(1).normal(0.005, 0.04, size=(240, 30))
    signal = noise.copy()
    signal[:, 0] += 0.02                     # one strategy genuinely better
    pbo_sig, med = pbo_cscv(signal, lambda m: m.mean(axis=0), n_chunks=8)
    assert pbo_sig == 0.0 and med == 1.0
    with pytest.raises(ValueError):
        pbo_cscv(noise, lambda m: m.mean(axis=0), n_chunks=7)


def test_switch_cost_and_breakeven():
    turnover, tax = switch_cost(np.array([1.0, 0.0]), np.array([0.6, 0.4]), gain_fraction=0.5)
    assert turnover == pytest.approx(0.4)
    assert tax == pytest.approx(0.4 * 0.5 * 0.26)
    # 1% a year repays a 5% cost in log(1/0.95)/log(1.01) years
    assert breakeven_years(0.01, 0.05) == pytest.approx(np.log(1 / 0.95) / np.log(1.01))
    assert breakeven_years(-0.01, 0.05) == float("inf")
    assert breakeven_years(0.01, 0.0) == 0.0


def test_optimizer_finds_known_optimum():
    # Riskless assets with constant returns: CE = return, so the optimum is
    # to fill the best asset to its cap, then the second best.
    R = np.tile([0.010, 0.006, 0.002], (60, 1))
    space = [{"ticker": t, "lo": 0.0, "hi": 0.5} for t in "ABC"]
    spec = EvalSpec(gammas=(2.0, 5.0), n_sim=20, horizon_years=1, block=12)
    res = optimize_robust(space, [World("w", R)], spec,
                          SearchSpec(population=200, generations=6, n_sim_final=40),
                          np.random.default_rng(0), screen_seed=1, final_seed=2)
    np.testing.assert_allclose(res.best_weights, [[0.5, 0.5, 0.0]] * 2, atol=0.02)


def test_optimizer_requires_fresh_final_seed():
    R = np.tile([0.01, 0.0], (24, 1))
    space = [{"ticker": t, "lo": 0.0, "hi": 1.0} for t in "AB"]
    with pytest.raises(ValueError, match="final_seed"):
        optimize_robust(space, [World("w", R)], EvalSpec(horizon_years=1), SearchSpec(),
                        np.random.default_rng(0), screen_seed=1, final_seed=1)
