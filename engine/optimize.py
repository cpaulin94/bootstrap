"""
engine.optimize — Single-objective evolutionary search of the robust score.

It reuses the feasibility-preserving operators of :mod:`engine.search`
(mixed exploration, convex crossover, CDHR local walks), but selects on
the scalar robust score of :mod:`engine.objective` instead of a Pareto
frontier. With one number there is an optimum to converge to, and several
gammas can share one evaluation pass (each gamma keeps its own elite).

Seed discipline (docs/design/PLAN_RESEARCH_BOT.md F5): the search optimises against
one fixed set of block draws (``screen_seed``), and a long search overfits
that particular draw. The finalists are therefore re-scored with MORE
simulations and a DIFFERENT seed (``final_seed``) before the winner is
picked, like a successive-halving / racing step.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace

import numpy as np

from engine.objective import EvalSpec, Evaluation, evaluate
from engine.search import crossover_portfolios, local_perturb_portfolios, sample_mixed_portfolios
from engine.worlds import World

log = logging.getLogger("bootstrap.optimize")


@dataclass(frozen=True)
class SearchSpec:
    population: int = 1500
    generations: int = 12
    elite: int = 40              # per gamma
    explore_frac: float = 0.25
    crossover_frac: float = 0.4  # of the non-exploration part; rest = local walks
    n_finalists: int = 12        # per gamma, re-scored at final fidelity
    n_sim_final: int = 8000


@dataclass
class OptimResult:
    gammas: tuple[float, ...]
    best_weights: np.ndarray      # (n_gammas, A)
    best_eval: Evaluation         # final-fidelity evaluation of best_weights (column g = gamma g)
    n_evaluated: int
    # One entry per generation: best screening score per gamma so far, and
    # how many distinct candidates were scored. Lets a viewer show the
    # search converging inside one iteration (it is not used for decisions).
    trace: list[dict] = field(default_factory=list)
    n_finalists: int = 0


def _dedupe(W: np.ndarray, decimals: int = 6) -> np.ndarray:
    _, keep = np.unique(np.round(W, decimals), axis=0, return_index=True)
    return W[np.sort(keep)]


def optimize_robust(
    space: list[dict],
    worlds: list[World],
    spec: EvalSpec,
    search: SearchSpec,
    rng: np.random.Generator,
    *,
    screen_seed: int,
    final_seed: int,
    extra_candidates: np.ndarray | None = None,
) -> OptimResult:
    """Maximise the robust score for every gamma in ``spec.gammas``.

    *space* is the search space in the column order of the worlds' return
    matrices. *extra_candidates* (e.g. baselines, the current portfolio)
    are injected into generation 0 so the optimum is never worse than them
    at screening fidelity.
    """
    if screen_seed == final_seed:
        raise ValueError("final_seed must differ from screen_seed (see module docstring)")
    n_g = len(spec.gammas)
    pop = sample_mixed_portfolios(space, search.population, rng)
    if len(pop) == 0:
        raise ValueError("Search space is infeasible (see engine.search logs)")
    if extra_candidates is not None and len(extra_candidates):
        pop = np.vstack([np.atleast_2d(extra_candidates), pop])

    archive_W = np.empty((0, pop.shape[1]))
    archive_S = np.empty((n_g, 0))
    trace: list[dict] = []
    for gen in range(search.generations):
        pop = _dedupe(pop)
        ev = evaluate(pop, worlds, spec, screen_seed)
        archive_W = np.vstack([archive_W, pop])
        archive_S = np.hstack([archive_S, ev.score])

        elite_idx = np.unique(np.concatenate(
            [np.argsort(-archive_S[g])[:search.elite] for g in range(n_g)]))
        elites = archive_W[elite_idx]
        # Keep the archive bounded to what can still matter.
        archive_W, archive_S = elites, archive_S[:, elite_idx]
        trace.append({"gen": gen, "n": int(len(pop)),
                      "best": [float(x) for x in archive_S.max(axis=1)]})
        log.debug("[OPT] gen %d: pop=%d best=%s", gen, len(pop),
                  np.round(archive_S.max(axis=1), 5))
        if gen == search.generations - 1:
            break

        n_explore = round(search.population * search.explore_frac)
        n_refine = search.population - n_explore
        n_cross = round(n_refine * search.crossover_frac)
        n_walk = n_refine - n_cross
        parts = [sample_mixed_portfolios(space, n_explore, rng)] if n_explore else []
        if n_cross and len(elites) >= 2:
            a = rng.integers(0, len(elites), n_cross)
            b = rng.integers(0, len(elites), n_cross)
            parts.append(crossover_portfolios(elites[a], elites[b], rng))
        if n_walk:
            s = rng.integers(0, len(elites), n_walk)
            # Cooling: long walks early, short walks late.
            steps = max(2, int(40 * (1 - gen / search.generations)))
            parts.append(local_perturb_portfolios(elites[s], space, rng, n_steps=steps))
        pop = np.vstack(parts)

    # ── racing: re-score finalists at higher fidelity with a fresh seed ──
    fin_idx = np.unique(np.concatenate(
        [np.argsort(-archive_S[g])[:search.n_finalists] for g in range(n_g)]))
    finalists = archive_W[fin_idx]
    final_spec = replace(spec, n_sim=search.n_sim_final)
    ev_f = evaluate(finalists, worlds, final_spec, final_seed)
    best = np.array([int(np.argmax(ev_f.score[g])) for g in range(n_g)])
    best_eval = ev_f.subset(best)
    return OptimResult(tuple(spec.gammas), finalists[best], best_eval,
                       n_evaluated=search.population * search.generations, trace=trace,
                       n_finalists=int(len(finalists)))
