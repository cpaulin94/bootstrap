"""Checks for engine.bands."""

import numpy as np

from engine.bands import (
    BandSearchSpec, band_objective, buy_only_floor, diversity_bonus, level_offset, run_band_indexed,
    sales_needed, search_all_bands, search_frontier, turnover,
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


def test_p1_risk_is_minus_first_percentile_return():
    world = _riskless([0.005, 0.0])                      # every path identical: p1 == p50
    spec = EvalSpec(n_sim=10, horizon_years=1, block=12)
    _, p50, risk = band_objective(np.array([[1.0, 0.0]]), world, spec, 0, (0.06, 0.07), [],
                                  BandSearchSpec(risk="p1"))
    np.testing.assert_allclose(risk, -p50)


def test_sales_needed_hand_computed():
    cur = np.array([0.5, 0.3, 0.2, 0.0])
    tgt = np.array([[0.2, 0.2, 0.2, 0.4],     # (1+k)t = .3 .3 .3 .6 -> sell .2 of A only
                    [0.5, 0.3, 0.2, 0.0]])    # same portfolio -> nothing to sell
    np.testing.assert_allclose(sales_needed(cur, tgt, 0.5), [0.2, 0.0])
    # without new money it is plain turnover
    np.testing.assert_allclose(sales_needed(cur, tgt[:1], 0.0), turnover(cur, tgt[:1]))


def test_buy_only_floor_means_no_sales():
    cur = np.array([0.4, 0.35, 0.25, 0.0])
    k = 0.5
    floor = buy_only_floor(cur, k)
    np.testing.assert_allclose(floor, cur / 1.5)
    free = 1 - floor.sum()                               # = k / (1 + k) = 1/3
    assert abs(free - 1 / 3) < 1e-12
    tgt = floor + np.array([0.0, 0.0, 0.1, free - 0.1])  # spend the new money on two assets
    assert sales_needed(cur, tgt, k)[0] < 1e-12
    # one point below a floor forces a sale of 1.5 points of the current portfolio
    worse = tgt + np.array([-0.01, 0.0, 0.0, 0.01])
    np.testing.assert_allclose(sales_needed(cur, worse, k), [0.015])


def test_diversity_bonus_lowers_objective_by_weight_times_extra_sources():
    rng = np.random.default_rng(0)
    world = World("w", np.column_stack([rng.normal(0.006, 0.04, 240), rng.normal(0.003, 0.01, 240)]))
    spec = EvalSpec(gammas=(3.0,), n_sim=300, horizon_years=10, block=12)
    W = np.array([[1.0, 0.0], [0.5, 0.5]])
    L = np.eye(2)                                   # each asset is its own source
    plain = BandSearchSpec(risk="p1")
    div = BandSearchSpec(risk="p1", diversity=((L, 0.001),))
    _, _, r0 = band_objective(W, world, spec, 0, (0.0, 1.0), [], plain)
    _, _, r1 = band_objective(W, world, spec, 0, (0.0, 1.0), [], div)
    # one source -> no bonus; two equal sources -> exp(ln 2) - 1 = 1 extra source -> 0.001
    np.testing.assert_allclose(r0 - r1, [0.0, 0.001], atol=1e-12)
    np.testing.assert_allclose(diversity_bonus(W, div.diversity), [0.0, 0.001])


def test_run_band_writes_one_progress_line_per_proposal(tmp_path):
    import json
    rng = np.random.default_rng(1)
    world = World("w", np.column_stack([rng.normal(0.007, 0.045, 240), rng.normal(0.003, 0.01, 240)]))
    space = [{"ticker": "A", "lo": 0.0, "hi": 1.0}, {"ticker": "B", "lo": 0.0, "hi": 1.0}]
    job = dict(index=3, space=space, world=world, spec=EvalSpec(gammas=(3.0,), n_sim=200, horizon_years=10, block=12),
               band=(0.0, 1.0), search=BandSearchSpec(population=60, generations=2, per_band=2, min_turnover=0.2),
               rng_seed=0, seed=0, progress=str(tmp_path / "progress.jsonl"))
    i, props = run_band_indexed(job)
    lines = [json.loads(x) for x in open(tmp_path / "progress.jsonl")]
    assert i == 3 and len(lines) == len(props) >= 1
    assert [x["rank"] for x in lines] == [p.rank for p in props]


def _two_asset_world():
    rng = np.random.default_rng(1)
    return World("w", np.column_stack([rng.normal(0.007, 0.045, 240), rng.normal(0.003, 0.01, 240)]))


def test_floor_makes_undiversified_portfolios_infeasible():
    world = _two_asset_world()
    spec = EvalSpec(gammas=(3.0,), n_sim=200, horizon_years=10, block=12)
    W = np.array([[1.0, 0.0], [0.5, 0.5]])
    L = np.eye(2)
    s = BandSearchSpec(risk="p1", floors=((L, 1.5),))
    cost, _, risk = band_objective(W, world, spec, 0, (0.0, 1.0), [], s)
    # one source: 0.5 short of the floor -> penalty 2.0 * 0.5; two equal sources: no penalty
    np.testing.assert_allclose(cost - risk, [1.0, 0.0], atol=1e-12)


def test_frontier_points_are_distinct_and_increasingly_diversified():
    world = _two_asset_world()
    space = [{"ticker": "A", "lo": 0.0, "hi": 1.0}, {"ticker": "B", "lo": 0.0, "hi": 1.0}]
    spec = EvalSpec(gammas=(3.0,), n_sim=200, horizon_years=10, block=12)
    search = BandSearchSpec(population=80, generations=3, risk="p1", retries=0)
    L = np.eye(2)
    props = search_frontier(space, world, spec, (0.0, 1.0), search, L, [1.2, 1.2, 1.5, 1.9],
                            np.random.default_rng(0), 0)
    from engine.metrics import effective_n_sources
    div = [float(effective_n_sources(p.weights, L)[0]) for p in props]
    assert props[0].level is None and all(p.level is not None for p in props[1:])
    assert all(b > a for a, b in zip(div, div[1:]))                 # strictly more diversified
    assert all(d >= (p.level or 0) - 1e-6 for d, p in zip(div, props))
    assert [p.rank for p in props] == list(range(1, len(props) + 1))
