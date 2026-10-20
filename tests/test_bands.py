"""Checks for engine.bands."""

import numpy as np

from engine.bands import (
    BandSearchSpec, band_objective, level_offset, search_all_bands, turnover,
)
from engine.objective import EvalSpec
from engine.worlds import World


def test_turnover():
    a = np.array([0.5, 0.5, 0.0])
    np.testing.assert_allclose(turnover(a, np.array([[0.5, 0.5, 0.0], [0.0, 0.5, 0.5], [0, 0, 1.0]])),
                               [0.0, 0.5, 1.0])


def _riskless(returns):
    """Constant monthly returns: median CAGR is exact and drawdown is 0."""
    return World("w", np.tile(returns, (60, 1)))


def test_band_objective_penalties():
    world = _riskless([0.005, 0.0])                      # asset A ~6.17%/yr, B 0%
    spec = EvalSpec(n_sim=10, horizon_years=1, block=12)
    W = np.array([[1.0, 0.0], [0.5, 0.5]])
    search = BandSearchSpec(min_turnover=0.3)
    cost, p50, risk = band_objective(W, world, spec, 0, (0.06, 0.07), [], search)
    np.testing.assert_allclose(p50, [1.005**12 - 1, 1.0025**12 - 1])
    np.testing.assert_allclose(risk, 0.0, atol=1e-12)
    assert cost[0] == 0.0 and cost[1] > 1.0              # second is ~3.5pp below the band
    cost2, _, _ = band_objective(W[:1], world, spec, 0, (0.06, 0.07), [W[0]], search)
    np.testing.assert_allclose(cost2, 2.0 * 0.3)         # identical to a previous proposal


def test_search_finds_different_in_band_proposals():
    rng = np.random.default_rng(0)
    world = World("w", rng.normal([0.009, 0.006, 0.004, 0.002], [0.05, 0.03, 0.02, 0.005], (240, 4)))
    space = [{"ticker": t, "lo": 0.0, "hi": 0.6} for t in "ABCD"]
    spec = EvalSpec(n_sim=300, horizon_years=4, block=12)
    search = BandSearchSpec(population=150, generations=6, per_band=3, min_turnover=0.25)
    props = search_all_bands(space, world, spec, [(0.04, 0.06)], search, rng, seed=1)
    assert len(props) >= 2
    for p in props:
        assert 0.04 <= p.ret_p50 < 0.06
        np.testing.assert_allclose(p.weights.sum(), 1.0)
        assert np.all(p.weights <= 0.6 + 1e-9)
    for i in range(len(props)):
        for j in range(i + 1, len(props)):
            assert turnover(props[i].weights, props[j].weights[None])[0] >= 0.25 - 1e-9
    # rank 1 is the least risky feasible portfolio found first
    assert props[0].risk <= min(p.risk for p in props[1:]) + 1e-12


def test_level_offset_is_zero_for_identical_draws():
    rng = np.random.default_rng(2)
    world = World("w", rng.normal(0.006, 0.04, (200, 3)))
    space = [{"ticker": t, "lo": 0.0, "hi": 1.0} for t in "ABC"]
    spec = EvalSpec(n_sim=200, horizon_years=2, block=12)
    assert level_offset(space, world, spec, 5, spec, 5, rng, n=50) == 0.0
    assert level_offset(space, world, spec, 5, spec, 6, rng, n=50) != 0.0
