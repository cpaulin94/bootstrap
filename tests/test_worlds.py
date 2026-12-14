"""Closed-form checks for engine.worlds."""

import numpy as np
import pytest

from engine.worlds import (
    build_worlds, equal_sharpe_prior, recenter_means, regime_balanced_probs,
    regime_labels, resample_history,
)


def _R(seed=0, T=240, A=3):
    return np.random.default_rng(seed).normal(0.006, 0.04, size=(T, A))


def test_equal_sharpe_prior_formula():
    R = _R()
    vol = R.std(axis=0) * np.sqrt(12)
    np.testing.assert_allclose(equal_sharpe_prior(R, 0.3, 0.02), 0.02 + 0.3 * vol)
    sh = np.array([0.1, 0.3, 0.5])
    np.testing.assert_allclose(equal_sharpe_prior(R, sh, 0.0), sh * vol)


def test_recenter_changes_only_the_mean():
    R = _R()
    target = np.array([0.03, 0.05, 0.07])
    S = recenter_means(R, target)
    np.testing.assert_allclose(S.mean(axis=0), target / 12)
    np.testing.assert_allclose(S.std(axis=0), R.std(axis=0))
    np.testing.assert_allclose(np.corrcoef(S.T), np.corrcoef(R.T))
    half = recenter_means(R, target, intensity=0.5)
    np.testing.assert_allclose(half.mean(axis=0), (R.mean(axis=0) + target / 12) / 2)
    np.testing.assert_allclose(recenter_means(R, target, 0.0), R)


def test_regime_labels_quadrants():
    # equity col 0, bond col 1; block = 1 so each month is its own block
    R = np.array([[0.01, 0.01], [0.01, -0.01], [-0.01, 0.01], [-0.01, -0.01]])
    np.testing.assert_array_equal(regime_labels(R, [0], [1], 1), [0, 1, 2, 3])


def test_regime_balanced_probs_equal_mass_per_present_regime():
    labels = np.array([0, 0, 0, 0, 0, 0, 1, 2, 2])     # regime 3 absent
    p = regime_balanced_probs(labels)
    np.testing.assert_allclose(p.sum(), 1.0)
    for r in (0, 1, 2):
        np.testing.assert_allclose(p[labels == r].sum(), 1 / 3)


def test_resample_history_is_made_of_contiguous_original_blocks():
    R = np.arange(100, dtype=float)[:, None] * np.ones((1, 2))
    H = resample_history(R, np.random.default_rng(0), block=10)
    assert H.shape == R.shape
    blocks = H[:, 0].reshape(10, 10)
    assert np.all(np.diff(blocks, axis=1) == 1)          # contiguous inside each block
    np.testing.assert_array_equal(H[:, 0], H[:, 1])      # all assets share the months


def test_build_worlds():
    R = _R(A=3)
    tickers = ["A", "B", "C"]
    types = {"A": "STOCK", "B": "BOND", "C": "GOLD"}
    ws = build_worlds(R, tickers, 12, types=types)
    assert [w.name for w in ws] == ["hist", "shrunk", "regime"]   # no views given
    ws = build_worlds(R, tickers, 12, types=types, views={"c": 0.1})
    views = next(w for w in ws if w.name == "views")
    shrunk = next(w for w in ws if w.name == "shrunk")
    assert views.returns[:, 2].mean() < shrunk.returns[:, 2].mean()
    np.testing.assert_allclose(views.returns[:, :2], shrunk.returns[:, :2])
    regime = next(w for w in ws if w.name == "regime")
    assert regime.start_probs.shape == (R.shape[0] - 11,)
    np.testing.assert_allclose(regime.start_probs.sum(), 1.0)


def test_regime_mix_zero_is_uniform_and_one_is_balanced():
    R = _R(A=2)
    types = {"A": "STOCK", "B": "BOND"}
    w0 = build_worlds(R, ["A", "B"], 12, types=types, include=("regime",), regime_mix=0.0)[0]
    np.testing.assert_allclose(w0.start_probs, 1 / len(w0.start_probs))
    w1 = build_worlds(R, ["A", "B"], 12, types=types, include=("regime",), regime_mix=1.0)[0]
    labels = regime_labels(R, [0], [1], 12)
    np.testing.assert_allclose(w1.start_probs, regime_balanced_probs(labels))


def test_build_worlds_errors():
    R = _R(A=2)
    with pytest.raises(ValueError, match="outside the universe"):
        build_worlds(R, ["A", "B"], 12, views={"GOLD": 0.1})
    with pytest.raises(ValueError, match="Unknown worlds"):
        build_worlds(R, ["A", "B"], 12, include=("nope",))
    # regime without a bond column is skipped, not an error
    assert [w.name for w in build_worlds(R, ["A", "B"], 12, types={"A": "STOCK"},
                                         include=("regime",))] == []
