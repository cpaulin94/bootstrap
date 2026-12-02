"""
engine.research — The per-iteration work of the research bot
(``scripts/research.py``): one resampled-efficiency draw, plus the
convergence measure of the bagged portfolio.

These functions live in the engine instead of the script so that
multiprocessing workers (macOS starts them with 'spawn', which re-imports
functions by module name) can import them however the script itself was
launched or imported.
"""

from __future__ import annotations

import logging
import time

import numpy as np

from engine.optimize import optimize_robust
from engine.worlds import build_worlds, resample_history


def make_builder(ctx: dict):
    """history -> worlds, with the run's settings."""
    def build(history: np.ndarray):
        return build_worlds(
            history, ctx["tickers"], ctx["spec"].block, types=ctx["types"],
            include=tuple(ctx["worlds"]), sharpe=ctx["sharpe"], rf=ctx["rf"],
            views=ctx["views"], regime_mix=ctx["regime_mix"],
        )
    return build


_CTX: dict = {}


def init_worker(ctx: dict) -> None:
    import warnings
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)
    _CTX.clear()
    _CTX.update(ctx)


def iteration_seeds(master: int, b: int) -> tuple[int, int, int]:
    g = np.random.default_rng([master, b])
    s = g.integers(0, 2**31 - 1, size=3)
    return int(s[0]), int(s[1]), int(s[2])


def run_iteration(b: int) -> dict:
    """One resampled-efficiency draw. Pure function of (context, b)."""
    ctx = _CTX
    t0 = time.perf_counter()
    rng_seed, screen_seed, final_seed = iteration_seeds(ctx["seed"], b)
    rng = np.random.default_rng(rng_seed)
    history = ctx["returns"] if b == 0 else resample_history(ctx["returns"], rng, ctx["history_block"])
    worlds = make_builder(ctx)(history)
    res = optimize_robust(
        ctx["space"], worlds, ctx["spec"], ctx["search"], rng,
        screen_seed=screen_seed, final_seed=final_seed,
        extra_candidates=ctx["extra"],
    )
    return {
        "b": b,
        "weights": res.best_weights.tolist(),
        "score": [float(res.best_eval.score[g, g]) for g in range(len(res.gammas))],
        "ce": {w: [float(res.best_eval.ce[k, g, g]) for g in range(len(res.gammas))]
               for k, w in enumerate(res.best_eval.world_names)},
        "elapsed": time.perf_counter() - t0,
        "trace": res.trace,
        "n_finalists": res.n_finalists,
    }


def bagged_weights(results: list[dict]) -> np.ndarray:
    """``(n_gammas, A)`` mean of the per-iteration optima (b >= 0)."""
    return np.mean([r["weights"] for r in results], axis=0)


def bagged_standard_error(results: list[dict]) -> float:
    """Largest standard error (any gamma, any asset) of the bagged weights:
    ``sd / sqrt(n)`` over the per-iteration optima. "Converged at 0.5 pp"
    then means every bagged weight is known to about ±0.5 pp. A
    moving-window "how much did it change lately" test would stop too early:
    that quantity shrinks like 1/n whether or not the mean is pinned down."""
    if len(results) < 2:
        return float("inf")
    W = np.array([r["weights"] for r in results])
    return float((W.std(axis=0, ddof=1) / np.sqrt(len(W))).max())
