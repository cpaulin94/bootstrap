"""Closed-form checks for engine.objective."""

import numpy as np
import pytest

from engine import objective
from engine.objective import (
    EvalSpec, ce_lognormal, certainty_equivalent, evaluate, simulate_world,
    simulate_world_monthly,
)
from engine.worlds import World


def test_ce_of_a_certain_outcome_is_that_outcome_for_every_gamma():
    lw = np.full((100, 3), 10 * np.log(1.05))
    for g in (1.0, 2.0, 5.0, 20.0):
        np.testing.assert_allclose(certainty_equivalent(lw, g, 10), 0.05, rtol=1e-12)


def test_ce_gamma_one_is_expected_log_growth():
    rng = np.random.default_rng(0)
    lw = rng.normal(0.5, 0.3, size=(1000, 2))
    np.testing.assert_allclose(certainty_equivalent(lw, 1.0, 10), np.expm1(lw.mean(axis=0) / 10))


def test_ce_matches_lognormal_closed_form():
    # log W_H ~ N(m, s^2)  =>  E[W^(1-g)] = exp((1-g) m + (1-g)^2 s^2 / 2)
    # =>  annual CE = exp((m - (g-1) s^2 / 2) / H) - 1
    rng = np.random.default_rng(1)
    m, s, H, g = 0.6, 0.4, 10, 3.0
    lw = rng.normal(m, s, size=(400_000, 1))
    expected = np.expm1((m - (g - 1) * s**2 / 2) / H)
    np.testing.assert_allclose(certainty_equivalent(lw, g, H), expected, atol=2e-4)


def test_ce_decreases_with_risk_aversion_and_is_overflow_safe():
    rng = np.random.default_rng(2)
    lw = rng.normal(0.5, 0.5, size=(5000, 1))
    ces = [certainty_equivalent(lw, g, 10)[0] for g in (1, 2, 5, 50)]
    assert all(a > b for a, b in zip(ces, ces[1:]))
    assert np.isfinite(certainty_equivalent(lw * 100, 50, 10)).all()


def test_ce_lognormal_constant_returns():
    r = np.full((120, 2), 0.01)
    np.testing.assert_allclose(ce_lognormal(r, 4.0), 1.01**12 - 1)


def _world(R, probs=None):
    return World("w", np.asarray(R, dtype=float), probs)


def test_constant_returns_give_exact_wealth_and_no_drawdown():
    R = np.full((60, 3), 0.01)
    spec = EvalSpec(n_sim=50, horizon_years=2, block=12)
    lw, dd = simulate_world(_world(R), np.array([[0.2, 0.3, 0.5]]), spec, np.random.default_rng(0))
    np.testing.assert_allclose(lw, 24 * np.log(1.01))
    np.testing.assert_allclose(dd, 0.0, atol=1e-15)


def test_block_and_monthly_agree_on_wealth_monthly_sees_deeper_drawdowns():
    rng = np.random.default_rng(3)
    R = rng.normal(0.005, 0.05, size=(200, 2))
    W = np.array([[1.0, 0.0], [0.5, 0.5]])
    spec = EvalSpec(n_sim=300, horizon_years=4, block=12)
    lw_b, dd_b = simulate_world(_world(R), W, spec, np.random.default_rng(9))
    lw_m, dd_m = simulate_world_monthly(_world(R), W, spec, np.random.default_rng(9))
    np.testing.assert_allclose(lw_b, lw_m, atol=1e-12)
    assert np.all(dd_m >= dd_b - 1e-12)
    assert np.any(dd_m > dd_b + 1e-6)


def test_known_drawdown():
    # One 12-month block: -50% in month 1, flat after. Every path is that block.
    R = np.zeros((12, 1))
    R[0, 0] = -0.5
    spec = EvalSpec(n_sim=10, horizon_years=1, block=12)
    _, dd_b = simulate_world(_world(R), np.array([[1.0]]), spec, np.random.default_rng(0))
    _, dd_m = simulate_world_monthly(_world(R), np.array([[1.0]]), spec, np.random.default_rng(0))
    np.testing.assert_allclose(dd_b, 0.5)
    np.testing.assert_allclose(dd_m, 0.5)


def test_chunking_does_not_change_results(monkeypatch):
    rng = np.random.default_rng(4)
    R = rng.normal(0.005, 0.04, size=(120, 4))
    W = rng.dirichlet(np.ones(4), size=37)
    spec = EvalSpec(n_sim=64, horizon_years=2, block=12)
    full = simulate_world(_world(R), W, spec, np.random.default_rng(5))
    monkeypatch.setattr(objective, "_MAX_CELLS", 64 * 5)   # chunks of 5 portfolios
    chunked = simulate_world(_world(R), W, spec, np.random.default_rng(5))
    np.testing.assert_allclose(full[0], chunked[0])
    np.testing.assert_allclose(full[1], chunked[1])


def test_common_random_numbers_across_calls():
    rng = np.random.default_rng(6)
    R = rng.normal(0.005, 0.04, size=(120, 3))
    W = rng.dirichlet(np.ones(3), size=5)
    spec = EvalSpec(n_sim=100, horizon_years=2, block=12)
    a = evaluate(W, [_world(R)], spec, seed=11)
    b = evaluate(W[2:3], [_world(R)], spec, seed=11)
    np.testing.assert_allclose(a.score[:, 2], b.score[:, 0])


def test_start_probs_restrict_sampling():
    R = np.zeros((24, 1))
    R[5, 0] = 0.10      # only the block starting at month 5 contains the gain...
    probs = np.zeros(13)
    probs[5] = 1.0      # ...and it is the only one ever drawn
    spec = EvalSpec(n_sim=20, horizon_years=1, block=12)
    lw, _ = simulate_world(_world(R, probs), np.array([[1.0]]), spec, np.random.default_rng(0))
    np.testing.assert_allclose(lw, np.log(1.10))


def test_robust_score_is_worst_world_and_dd_penalty():
    R = np.full((60, 1), 0.01)
    worlds = [World("good", R), World("bad", R * 0.5)]
    spec = EvalSpec(gammas=(3.0,), n_sim=10, horizon_years=1, block=12)
    ev = evaluate(np.array([[1.0]]), worlds, spec, 0)
    np.testing.assert_allclose(ev.score[0, 0], 1.005**12 - 1)
    ev_mean = evaluate(np.array([[1.0]]), worlds, EvalSpec(**{**spec.__dict__, "aggregate": "mean"}), 0)
    np.testing.assert_allclose(ev_mean.score[0, 0], ((1.005**12 - 1) + (1.01**12 - 1)) / 2)

    Rdd = np.zeros((12, 1))
    Rdd[0, 0] = -0.4
    ev_dd = evaluate(np.array([[1.0]]), [World("x", Rdd)],
                     EvalSpec(gammas=(3.0,), n_sim=10, horizon_years=1, block=12, dd_limit=0.3), 0)
    np.testing.assert_allclose(ev_dd.score[0, 0], -0.4 - 2.0 * 0.1)


def test_spec_validation():
    with pytest.raises(ValueError, match="multiple of block"):
        EvalSpec(horizon_years=1, block=5).validate()
    with pytest.raises(ValueError):
        EvalSpec(aggregate="max").validate()


def test_matches_the_existing_monte_carlo_engine_exactly():
    """The research bot's evaluator is a portfolio-vectorised re-implementation
    of engine.simulation.simulate (block_size > 1) + engine.metrics: same block
    table, same rng.integers draw, so with the same seed it must reproduce
    terminal wealth, annualised-return percentiles and max_dd_depth_p2 exactly."""
    from engine.metrics import compute_metrics
    from engine.simulation import simulate

    rng = np.random.default_rng(12)
    R = rng.normal(0.006, 0.04, size=(300, 4))
    w = np.array([0.4, 0.3, 0.2, 0.1])
    paths = simulate(w, R, 2000, 120, np.random.default_rng(42), block_size=12)
    m = compute_metrics(paths, 10, 120, block_size=12)
    lw, dd = simulate_world(_world(R), w[None], EvalSpec(n_sim=2000, horizon_years=10, block=12),
                            np.random.default_rng(42))
    np.testing.assert_allclose(np.exp(lw[:, 0]), paths[:, -1], rtol=1e-12)
    for p in (1, 5, 50):
        np.testing.assert_allclose(np.percentile(np.expm1(lw[:, 0] / 10), p),
                                   m[f"annualised_return_p{p}"], atol=1e-6)
    np.testing.assert_allclose(np.percentile(dd[:, 0], 98), m["max_dd_depth_p2"], atol=1e-6)


def test_p1_is_first_percentile_of_terminal_wealth():
    rng = np.random.default_rng(3)
    world = World("w", rng.normal(0.006, 0.04, (120, 2)))
    spec = EvalSpec(gammas=(3.0,), n_sim=5000, horizon_years=2, block=12)
    W = np.array([[1.0, 0.0], [0.4, 0.6]])
    ev = evaluate(W, [world], spec, seed=4)
    lw, _ = simulate_world(world, W, spec, objective.world_rng(4, 0))
    np.testing.assert_allclose(ev.ret_p1[0], np.expm1(np.percentile(lw, 1, axis=0) / 2))
    assert np.all(ev.ret_p1 < ev.ret_p5)
    np.testing.assert_allclose(ev.subset([1]).ret_p1, ev.ret_p1[:, [1]])
