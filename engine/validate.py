"""
engine.validate — Turning scores into a decision.

* :func:`baseline_portfolios` — 1/N and inverse-volatility. DeMiguel,
  Garlappi & Uppal (2009) found that most optimised portfolios fail to beat
  1/N out of sample, so any candidate has to beat these.
* :func:`resampled_scores` + :func:`equivalence_set` — re-score candidates
  on many resampled histories (parameter uncertainty), rank them by their
  expected score over those histories, and keep every candidate within an
  economically negligible tolerance of the best (in the spirit of the Model
  Confidence Set, Hansen, Lunde & Nason 2011). Inside that set the choice
  should go by parsimony (:func:`simplicity_key`), not by the last decimal
  of a score.
* :func:`pbo_cscv` — Probability of Backtest Overfitting via
  combinatorially symmetric cross-validation (Bailey, Borwein, López de
  Prado & Zhu 2017).
* :func:`switch_cost` — a switch realises capital gains, and on a taxable
  account that cost is certain, while the improvement is only an estimate.
"""

from __future__ import annotations

import itertools
from typing import Callable, Optional

import numpy as np

from engine.objective import EvalSpec, evaluate
from engine.worlds import World, resample_history


# ═══════════════════════════════════════════════════════════════════════════
# Baselines
# ═══════════════════════════════════════════════════════════════════════════

def project_to_space(w: np.ndarray, lo: np.ndarray, hi: np.ndarray, iters: int = 100) -> np.ndarray:
    """Euclidean projection of *w* onto ``{lo <= x <= hi, sum(x) = 1}``
    (bisection on the shift ``x = clip(w - tau, lo, hi)``)."""
    a, b = float((w - hi).min()) - 1.0, float((w - lo).max()) + 1.0
    for _ in range(iters):
        tau = 0.5 * (a + b)
        if np.clip(w - tau, lo, hi).sum() > 1.0:
            a = tau
        else:
            b = tau
    return np.clip(w - 0.5 * (a + b), lo, hi)


def baseline_portfolios(returns: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> dict[str, np.ndarray]:
    """``1/N`` and ``inverse-vol`` (naive risk parity), projected into the
    search-space bounds so they are comparable to the optimised candidates."""
    k = returns.shape[1]
    inv = 1.0 / (returns.std(axis=0) + 1e-12)
    return {
        "1/N": project_to_space(np.full(k, 1.0 / k), lo, hi),
        "inverse-vol": project_to_space(inv / inv.sum(), lo, hi),
    }


# ═══════════════════════════════════════════════════════════════════════════
# Equivalence under parameter uncertainty
# ═══════════════════════════════════════════════════════════════════════════

def resampled_scores(
    W: np.ndarray,
    history: np.ndarray,
    build: Callable[[np.ndarray], list[World]],
    spec: EvalSpec,
    n_histories: int,
    seed: int,
    history_block: int = 24,
) -> np.ndarray:
    """Robust score of every row of *W* on *n_histories* resampled histories.

    *build* turns one history into its worlds (the same settings as the
    search). Returns ``(n_histories, n_gammas, N)``. Every candidate shares
    each history and each block draw, so the differences between candidates
    are what gets measured, not the noise.
    """
    out = np.empty((n_histories, len(spec.gammas), np.atleast_2d(W).shape[0]))
    for b in range(n_histories):
        h = resample_history(history, np.random.default_rng([seed, 7919, b]), history_block)
        out[b] = evaluate(W, build(h), spec, seed + 104729 * (b + 1)).score
    return out


def equivalence_set(scores: np.ndarray, tolerance: float = 0.001) -> tuple[int, np.ndarray, np.ndarray]:
    """From ``(n_histories, N)`` scores: the best candidate, each candidate's
    probability of scoring >= the best across histories (informational),
    and the mask of candidates that are equivalent to the best.

    "Best" is the highest MEAN score across resampled histories: expected
    utility integrated over parameter uncertainty, which is the
    decision-theoretic choice when the true parameters are unknown.
    "Equivalent" means a mean score within *tolerance* (annual CE, e.g.
    0.001 = 0.1 pp/year) of the best: a difference too small to matter,
    so the choice among these goes by simplicity.

    A rule based only on P(>= best), which was the first version, is the
    wrong test. A very volatile portfolio (e.g. 52% gold) wins in a few
    histories and therefore passes it, even though it is clearly worse on
    average.
    """
    mean = scores.mean(axis=0)
    best = int(np.argmax(mean))
    p = (scores >= scores[:, [best]] - 1e-12).mean(axis=0)
    return best, p, mean >= mean[best] - tolerance


def simplicity_key(w: np.ndarray, ter: Optional[np.ndarray] = None,
                   current: Optional[np.ndarray] = None, min_weight: float = 0.02):
    """Sort key for choosing inside an equivalence set: fewest meaningful
    holdings first, then lowest weighted TER, then least turnover from the
    current portfolio."""
    n_hold = int((w >= min_weight).sum())
    cost = float(w @ ter) if ter is not None else 0.0
    turn = 0.5 * float(np.abs(w - current).sum()) if current is not None else 0.0
    return (n_hold, round(cost, 4), round(turn, 4))


def round_portfolio(w: np.ndarray, lo: np.ndarray, hi: np.ndarray,
                    step: float = 0.01, min_weight: float = 0.02) -> np.ndarray:
    """An investable version: drop weights below *min_weight* (unless ``lo``
    requires them), then round to multiples of *step* with the
    largest-remainder method, so the result still sums to exactly 1."""
    keep = (w >= min_weight) | (lo > 0)
    # Dropping small weights can leave caps that no longer reach 100%
    # (e.g. three assets capped at 30%): re-admit the largest dropped ones.
    for j in np.argsort(-w):
        if hi[keep].sum() >= 1.0 - 1e-9:
            break
        keep[j] = True
    w = np.where(keep, w, 0.0)
    w = project_to_space(w / w.sum(), np.where(keep, lo, 0.0), np.where(keep, hi, 0.0))
    units = int(round(1.0 / step))
    raw = w * units
    base = np.floor(raw + 1e-9)
    short = units - int(base.sum())
    order = np.argsort(-(raw - base))
    base[order[:short]] += 1
    return base / units


# ═══════════════════════════════════════════════════════════════════════════
# Backtest overfitting
# ═══════════════════════════════════════════════════════════════════════════

def pbo_cscv(
    monthly: np.ndarray,
    score: Callable[[np.ndarray], np.ndarray],
    n_chunks: int = 12,
) -> tuple[float, float]:
    """Probability of Backtest Overfitting (CSCV).

    *monthly* is ``(T, N)``, the monthly returns of N candidate strategies.
    The months are split into *n_chunks* contiguous chunks. For every way of
    picking half the chunks as in-sample (the rest out-of-sample), the
    in-sample winner's out-of-sample relative rank ``r`` is recorded.
    PBO = P(r <= 0.5), the probability that the selected strategy lands in
    the bottom half out of sample. Returns ``(pbo, median r)``.

    For reference: ~0.5 means selecting is no better than chance, ~0 means
    the selection generalises. The median ``r`` near 1 means the in-sample
    winner stays near the top.
    """
    T, N = monthly.shape
    if N < 2:
        raise ValueError("pbo_cscv needs at least 2 candidates")
    if n_chunks % 2:
        raise ValueError("n_chunks must be even")
    chunks = np.array_split(np.arange(T), n_chunks)
    ranks = []
    for comb in itertools.combinations(range(n_chunks), n_chunks // 2):
        ins = np.concatenate([chunks[i] for i in comb])
        oos = np.concatenate([chunks[i] for i in range(n_chunks) if i not in comb])
        s_in, s_out = score(monthly[ins]), score(monthly[oos])
        w = int(np.argmax(s_in))
        ranks.append((np.sum(s_out < s_out[w]) + 0.5 * (np.sum(s_out == s_out[w]) - 1)) / (N - 1))
    ranks = np.asarray(ranks)
    return float(np.mean(ranks <= 0.5)), float(np.median(ranks))


# ═══════════════════════════════════════════════════════════════════════════
# Switching cost
# ═══════════════════════════════════════════════════════════════════════════

def switch_cost(w_from: np.ndarray, w_to: np.ndarray, gain_fraction: float,
                tax_rate: float = 0.26) -> tuple[float, float]:
    """``(turnover, tax as a fraction of wealth)`` of moving from *w_from* to
    *w_to* in one go by selling. *gain_fraction* is the unrealised gain as a
    share of current value (0.3 = 30% of the position is gain). This ignores
    that gains differ by position and that losses on some positions can
    offset gains on others; a switch done through new contributions costs
    nothing."""
    turnover = 0.5 * float(np.abs(np.asarray(w_to) - np.asarray(w_from)).sum())
    return turnover, turnover * gain_fraction * tax_rate


def breakeven_years(ce_gain: float, cost: float) -> float:
    """Years for an annual CE advantage *ce_gain* to repay an up-front *cost*
    (both as fractions). ``inf`` when there is no advantage."""
    if ce_gain <= 0:
        return float("inf")
    if cost <= 0:
        return 0.0
    return float(np.log(1.0 / (1.0 - cost)) / np.log1p(ce_gain))
