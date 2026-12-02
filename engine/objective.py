"""
engine.objective — One robust scalar score per portfolio.

Why a scalar: a 5-objective Pareto frontier has hundreds of non-dominated
points and, by construction, no answer. Choosing among them needs a
utility function, and until now that function was applied by eye, one
saved portfolio at a time. Here it is explicit: the CRRA certainty
equivalent

    CE_gamma = ( E[ W_H^(1-gamma) ] )^(1 / ((1-gamma) H)) - 1        (annualised)

of terminal wealth ``W_H`` over the bootstrap paths: the guaranteed annual
return the investor would accept instead of the risky distribution.
``gamma`` is the only knob (1 = log utility / Kelly, 2-3 = moderate,
5+ = conservative). The robust score is the worst CE across worlds
(:mod:`engine.worlds`), optionally penalised by a drawdown limit.

Evaluation is vectorised over PORTFOLIOS as well as simulations: for a
block bootstrap the portfolio's return over a block is just a lookup into
a precomputed ``(n_block_starts, n_portfolios)`` table, so thousands of
candidates cost one gather per horizon step. All candidates in a call
share the same block draws per world (common random numbers, same rule as
``engine.runner.run_multi_streaming``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from engine.worlds import World

# Keep the (n_sim, chunk) working arrays around 40 MB each.
_MAX_CELLS = 5_000_000


@dataclass(frozen=True)
class EvalSpec:
    gammas: tuple[float, ...] = (2.0, 3.0, 5.0)
    n_sim: int = 2000
    horizon_years: int = 10
    block: int = 12
    dd_limit: Optional[float] = None   # e.g. 0.35 -> penalise max_dd_p{dd_pct} above 35%
    dd_pct: float = 2.0                # "worst 2%" as in cfg.BAD_PERCENTILE
    aggregate: str = "min"             # "min" | "mean" across worlds

    @property
    def horizon_months(self) -> int:
        return self.horizon_years * 12

    def validate(self) -> None:
        if self.horizon_months % self.block:
            raise ValueError(
                f"horizon {self.horizon_months} months is not a multiple of block "
                f"{self.block}; pick a block that divides it (e.g. 6, 12, 24)")
        if self.aggregate not in ("min", "mean"):
            raise ValueError(f"aggregate must be 'min' or 'mean', got {self.aggregate!r}")
        if not self.gammas or any(g <= 0 for g in self.gammas):
            raise ValueError(f"gammas must be positive, got {self.gammas}")


# ═══════════════════════════════════════════════════════════════════════════
# Utility
# ═══════════════════════════════════════════════════════════════════════════

def certainty_equivalent(log_wealth: np.ndarray, gamma: float, years: float) -> np.ndarray:
    """Annualised CRRA certainty equivalent from terminal LOG wealth.

    *log_wealth* is ``(n_sim, N)``; returns ``(N,)``. Computed in log space
    (log-mean-exp) so large gamma cannot overflow. ``gamma == 1`` is the
    log-utility limit, i.e. the expected log growth.
    """
    lw = np.asarray(log_wealth, dtype=float)
    if abs(gamma - 1.0) < 1e-12:
        return np.expm1(lw.mean(axis=0) / years)
    a = (1.0 - gamma) * lw
    m = a.max(axis=0)
    log_mean = m + np.log(np.mean(np.exp(a - m), axis=0))
    return np.expm1(log_mean / ((1.0 - gamma) * years))


def ce_lognormal(monthly_returns: np.ndarray, gamma: float) -> np.ndarray:
    """Closed-form CE for i.i.d. lognormal monthly returns:
    ``exp(12 * (mu_log - (gamma - 1) / 2 * var_log)) - 1``.

    A cheap approximation, used where a full bootstrap per sub-sample would be
    too slow (the CSCV overfitting test in :mod:`engine.validate`)."""
    lg = np.log1p(monthly_returns)
    return np.expm1(12.0 * (lg.mean(axis=0) - 0.5 * (gamma - 1.0) * lg.var(axis=0)))


# ═══════════════════════════════════════════════════════════════════════════
# Simulation
# ═══════════════════════════════════════════════════════════════════════════

def draw_block_starts(
    n_starts: int,
    n_sim: int,
    n_steps: int,
    rng: np.random.Generator,
    probs: Optional[np.ndarray] = None,
) -> np.ndarray:
    """``(n_sim, n_steps)`` block-start indices, uniform or weighted."""
    if probs is None:
        return rng.integers(0, n_starts, size=(n_sim, n_steps))
    if len(probs) != n_starts:
        raise ValueError(f"start_probs has {len(probs)} entries, expected {n_starts}")
    return rng.choice(n_starts, size=(n_sim, n_steps), p=probs)


def _block_log_growth(returns: np.ndarray, W: np.ndarray, block: int) -> np.ndarray:
    """``(n_starts, N)`` log growth of each portfolio over each overlapping block
    (monthly rebalancing, same convention as ``engine.simulation.simulate``)."""
    with np.errstate(all="ignore"):   # Accelerate BLAS spurious warnings, see simulation.py
        port = returns @ W.T
    c = np.vstack([np.zeros((1, W.shape[0])), np.cumsum(np.log1p(port), axis=0)])
    return c[block:] - c[:-block]


def simulate_world(
    world: World,
    W: np.ndarray,
    spec: EvalSpec,
    rng: np.random.Generator,
    *,
    track_drawdown: bool = True,
) -> tuple[np.ndarray, Optional[np.ndarray]]:
    """Terminal log wealth ``(n_sim, N)`` and per-path max drawdown ``(n_sim, N)``.

    Drawdown is measured at BLOCK endpoints, so it understates intra-block
    troughs (AUDIT.md M3); :func:`simulate_world_monthly` is the exact
    monthly-resolution version for the few finalists in a report.
    """
    spec.validate()
    W = np.atleast_2d(W)
    n_steps = spec.horizon_months // spec.block
    n_starts = world.returns.shape[0] - spec.block + 1
    if n_starts < 1:
        raise ValueError(f"history of {world.returns.shape[0]} months is shorter than block {spec.block}")
    idx = draw_block_starts(n_starts, spec.n_sim, n_steps, rng, world.start_probs)

    N = W.shape[0]
    lw = np.empty((spec.n_sim, N))
    dd = np.empty((spec.n_sim, N)) if track_drawdown else None
    chunk = max(1, _MAX_CELLS // spec.n_sim)
    for c0 in range(0, N, chunk):
        bg = _block_log_growth(world.returns, W[c0:c0 + chunk], spec.block)
        acc = np.zeros((spec.n_sim, bg.shape[1]))
        peak = np.zeros_like(acc)
        worst = np.zeros_like(acc)
        for s in range(n_steps):
            acc += bg[idx[:, s]]
            if track_drawdown:
                np.maximum(peak, acc, out=peak)
                np.maximum(worst, peak - acc, out=worst)
        lw[:, c0:c0 + chunk] = acc
        if track_drawdown:
            dd[:, c0:c0 + chunk] = -np.expm1(-worst)
    return lw, dd


def simulate_world_monthly(
    world: World,
    W: np.ndarray,
    spec: EvalSpec,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Like :func:`simulate_world` but tracks every month inside each block,
    so the max drawdown is exact. ``O(n_sim * horizon_months * N)``; meant
    for a handful of portfolios, not a search."""
    spec.validate()
    W = np.atleast_2d(W)
    n_steps = spec.horizon_months // spec.block
    n_starts = world.returns.shape[0] - spec.block + 1
    idx = draw_block_starts(n_starts, spec.n_sim, n_steps, rng, world.start_probs)
    months = (idx[:, :, None] + np.arange(spec.block)[None, None, :]).reshape(spec.n_sim, -1)
    with np.errstate(all="ignore"):
        port = np.log1p(world.returns @ W.T)          # (T, N)
    lw = np.empty((spec.n_sim, W.shape[0]))
    dd = np.empty_like(lw)
    for j in range(W.shape[0]):
        path = np.cumsum(port[months, j], axis=1)      # (n_sim, H)
        peak = np.maximum.accumulate(np.maximum(path, 0.0), axis=1)
        lw[:, j] = path[:, -1]
        dd[:, j] = -np.expm1(-(peak - path).max(axis=1))
    return lw, dd


# ═══════════════════════════════════════════════════════════════════════════
# Scoring
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class Evaluation:
    """Scores for N portfolios. Arrays are indexed ``[world, ...]`` in
    ``world_names`` order and ``[gamma, ...]`` in ``spec.gammas`` order."""
    world_names: list[str]
    ce: np.ndarray            # (n_worlds, n_gammas, N)
    ret_p5: np.ndarray        # (n_worlds, N) 5th-percentile annualised return
    ret_p50: np.ndarray       # (n_worlds, N)
    max_dd: np.ndarray        # (n_worlds, N) max drawdown at the (100 - dd_pct) percentile
    score: np.ndarray         # (n_gammas, N) robust, penalised
    ret_p1: Optional[np.ndarray] = None   # (n_worlds, N) 1st-percentile annualised return

    def subset(self, cols) -> "Evaluation":
        return Evaluation(self.world_names, self.ce[:, :, cols], self.ret_p5[:, cols],
                          self.ret_p50[:, cols], self.max_dd[:, cols], self.score[:, cols],
                          None if self.ret_p1 is None else self.ret_p1[:, cols])


def world_rng(seed: int, k: int) -> np.random.Generator:
    """Per-world generator: common random numbers for every portfolio in a
    world, independent draws across worlds."""
    return np.random.default_rng([int(seed), int(k)])


def evaluate(
    W: np.ndarray,
    worlds: list[World],
    spec: EvalSpec,
    seed: int,
    *,
    monthly: bool = False,
) -> Evaluation:
    """Evaluate every row of *W* (``(N, A)``) in every world.

    Same *seed* (and same worlds) means the same block draws, so scores are
    comparable across calls. Never compare scores computed with different
    seeds or worlds (the ``sim_seed`` rule in CLAUDE.md).
    """
    W = np.atleast_2d(np.asarray(W, dtype=float))
    years = float(spec.horizon_years)
    sim = simulate_world_monthly if monthly else simulate_world
    ce, p1, p5, p50, mdd = [], [], [], [], []
    for k, w in enumerate(worlds):
        lw, dd = sim(w, W, spec, world_rng(seed, k))
        ce.append(np.stack([certainty_equivalent(lw, g, years) for g in spec.gammas]))
        q = np.percentile(lw, [1, 5, 50], axis=0)
        p1.append(np.expm1(q[0] / years))
        p5.append(np.expm1(q[1] / years))
        p50.append(np.expm1(q[2] / years))
        mdd.append(np.percentile(dd, 100.0 - spec.dd_pct, axis=0))
    ce_a, mdd_a = np.stack(ce), np.stack(mdd)
    agg = ce_a.min(axis=0) if spec.aggregate == "min" else ce_a.mean(axis=0)
    if spec.dd_limit is not None:
        # Soft penalty (not -inf) so an optimizer starting from infeasible
        # points still gets a gradient toward the limit.
        excess = np.maximum(mdd_a.max(axis=0) - spec.dd_limit, 0.0)
        agg = agg - 2.0 * excess[None, :]
    return Evaluation([w.name for w in worlds], ce_a, np.stack(p5), np.stack(p50), mdd_a, agg,
                      np.stack(p1))
