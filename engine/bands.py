"""
engine.bands — Minimum-risk portfolios inside return bands, several per band
and deliberately different from each other.

The question it answers: "if I want roughly X% a year, what is the least
risky way to get it, and what genuinely different alternatives are there?"
For each band ``[lo, hi)`` of median annualised return, it runs a small
evolutionary search (the feasibility-preserving operators of
:mod:`engine.search`) that minimises a risk measure, subject to

* the median return falling inside the band (penalty outside), and
* for the k-th proposal of a band, being at least ``min_turnover`` away from
  proposals 1..k-1, where turnover is ``0.5 * sum|w - w'|``, the share of
  the portfolio you would have to trade to go from one to the other
  (penalty when closer). This is sequential niching: without it every
  proposal would be a small variation of the first one.

Search runs at block resolution with a fixed seed (common random numbers,
see :mod:`engine.objective`). :func:`finalize` then re-measures every
proposal with more paths, a fresh seed and MONTHLY-resolution drawdowns, so
a proposal whose band membership was only luck of the screening draw is
visible as such.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional

import numpy as np

from engine.metrics import effective_n_sources
from engine.objective import EvalSpec, evaluate
from engine.search import crossover_portfolios, local_perturb_portfolios, sample_mixed_portfolios
from engine.worlds import World

RISK_MEASURES = ("max_dd", "p5", "p1")

# Penalty weights. Band violation is in return units (0.01 = 1pp), turnover
# shortfall in portfolio share. Both dominate any feasible risk difference.
_BAND_PENALTY = 50.0
_DISTANCE_PENALTY = 2.0
# Shortfall below a diversification floor, per effective source missing (see BandSearchSpec.floors).
_FLOOR_PENALTY = 2.0


@dataclass(frozen=True)
class BandSearchSpec:
    population: int = 1200
    generations: int = 14
    elite: int = 40
    explore_frac: float = 0.3
    crossover_frac: float = 0.4
    per_band: int = 4
    min_turnover: float = 0.30
    risk: str = "max_dd"          # "max_dd" (minimise), "p5" / "p1" (maximise 5th / 1st-pct return)
    retries: int = 2              # extra attempts, each with 2x the generations, before giving up
    # Tie-breakers "at equal risk": ((loadings (A, S), weight), ...). Each lowers the objective by
    # weight * (effective_n_sources(W, loadings) - 1), in the units of the risk measure.
    diversity: tuple = ()
    # Hard minimums (epsilon constraints): ((loadings (A, S), minimum), ...). A portfolio with
    # effective_n_sources(W, loadings) < minimum is infeasible, like one outside the band.
    floors: tuple = ()


@dataclass
class Proposal:
    band: tuple[float, float]
    rank: int                     # 1 = least risky in its band
    weights: np.ndarray
    ret_p50: float                # screening fidelity
    risk: float                   # max_dd (fraction), -p5 or -p1; lower is better
    level: Optional[float] = None  # frontier search: the diversification floor it was found under


def turnover(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Share of the portfolio traded to go from *a* to each row of *b*."""
    return 0.5 * np.abs(np.atleast_2d(b) - a).sum(axis=1)


def sales_needed(current: np.ndarray, target: np.ndarray, injection: float) -> np.ndarray:
    """Share of the *current* portfolio that has to be sold to reach each row of
    *target* when new money worth ``injection`` x the current value is added and
    nothing else is sold: ``sum_i max(0, current_i - target_i * (1 + injection))``."""
    return np.maximum(current - np.atleast_2d(target) * (1.0 + injection), 0.0).sum(axis=1)


def buy_only_floor(current: np.ndarray, injection: float) -> np.ndarray:
    """Smallest weights a target may give each asset to be reachable from *current*
    WITHOUT selling, with new money worth ``injection`` x the current value:
    ``current / (1 + injection)``. Targets at or above these floors have
    ``sales_needed == 0``."""
    if injection < 0:
        raise ValueError(f"injection must be >= 0, got {injection}")
    return np.asarray(current, dtype=float) / (1.0 + injection)


def diversity_bonus(W: np.ndarray, diversity: tuple) -> np.ndarray:
    """Sum over ``(loadings, weight)`` of ``weight * (effective_n_sources(W, loadings) - 1)``."""
    W = np.atleast_2d(W)
    bonus = np.zeros(len(W))
    for loadings, weight in diversity:
        bonus += weight * (effective_n_sources(W, loadings) - 1.0)
    return bonus


def _risk_of(ev, risk: str) -> np.ndarray:
    if risk == "max_dd":
        return ev.max_dd[0]
    if risk == "p5":
        return -ev.ret_p5[0]
    if risk == "p1":
        return -ev.ret_p1[0]
    raise ValueError(f"risk must be one of {RISK_MEASURES}, got {risk!r}")


def band_objective(
    W: np.ndarray,
    world: World,
    spec: EvalSpec,
    seed: int,
    band: tuple[float, float],
    previous: list[np.ndarray],
    search: BandSearchSpec,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(penalised cost, ret_p50, risk)`` for each row of *W*; lower cost is better.

    With ``search.diversity`` set, ``risk`` is the objective actually minimised:
    the risk measure minus the diversity bonus (see :func:`diversity_bonus`)."""
    ev = evaluate(W, [world], spec, seed)
    p50 = ev.ret_p50[0]
    risk = _risk_of(ev, search.risk) - diversity_bonus(W, search.diversity)
    lo, hi = band
    viol = np.maximum(lo - p50, 0.0) + np.maximum(p50 - hi, 0.0)
    cost = risk + _BAND_PENALTY * viol
    if previous:
        dmin = np.min(np.stack([turnover(p, W) for p in previous]), axis=0)
        cost = cost + _DISTANCE_PENALTY * np.maximum(search.min_turnover - dmin, 0.0)
    for loadings, minimum in search.floors:
        cost = cost + _FLOOR_PENALTY * np.maximum(minimum - effective_n_sources(W, loadings), 0.0)
    return cost, p50, risk


def search_band(
    space: list[dict],
    world: World,
    spec: EvalSpec,
    band: tuple[float, float],
    previous: list[np.ndarray],
    search: BandSearchSpec,
    rng: np.random.Generator,
    seed: int,
    extra: Optional[np.ndarray] = None,
) -> tuple[np.ndarray, float, float, float]:
    """Best portfolio for one band given earlier proposals.

    Returns ``(weights, cost, ret_p50, risk)``. ``cost > risk`` means a
    constraint (band or distance) could not be met.
    """
    pop = sample_mixed_portfolios(space, search.population, rng)
    if len(pop) == 0:
        raise ValueError("Search space is infeasible")
    if extra is not None and len(extra):
        pop = np.vstack([np.atleast_2d(extra), pop])
    arch_W = np.empty((0, pop.shape[1]))
    arch_c = np.empty(0)
    arch_p = np.empty(0)
    arch_r = np.empty(0)
    for gen in range(search.generations):
        c, p, r = band_objective(pop, world, spec, seed, band, previous, search)
        arch_W = np.vstack([arch_W, pop])
        arch_c, arch_p, arch_r = np.r_[arch_c, c], np.r_[arch_p, p], np.r_[arch_r, r]
        keep = np.argsort(arch_c)[:search.elite]
        arch_W, arch_c, arch_p, arch_r = arch_W[keep], arch_c[keep], arch_p[keep], arch_r[keep]
        if gen == search.generations - 1:
            break
        n_exp = round(search.population * search.explore_frac)
        n_ref = search.population - n_exp
        n_x = round(n_ref * search.crossover_frac)
        parts = [sample_mixed_portfolios(space, n_exp, rng)] if n_exp else []
        if n_x and len(arch_W) >= 2:
            a = rng.integers(0, len(arch_W), n_x)
            b = rng.integers(0, len(arch_W), n_x)
            parts.append(crossover_portfolios(arch_W[a], arch_W[b], rng))
        n_w = n_ref - n_x
        if n_w:
            s = rng.integers(0, len(arch_W), n_w)
            steps = max(2, int(40 * (1 - gen / search.generations)))
            parts.append(local_perturb_portfolios(arch_W[s], space, rng, n_steps=steps))
        pop = np.vstack(parts)
    return arch_W[0], float(arch_c[0]), float(arch_p[0]), float(arch_r[0])


def search_all_bands(
    space: list[dict],
    world: World,
    spec: EvalSpec,
    bands: list[tuple[float, float]],
    search: BandSearchSpec,
    rng: np.random.Generator,
    seed: int,
    extra: Optional[np.ndarray] = None,
    on_found=None,
) -> list[Proposal]:
    """Sequential niching in every band. A proposal that cannot satisfy both
    the band and the distance constraint is dropped (the band has no more
    genuinely different options), and so are the later ones of that band."""
    out: list[Proposal] = []
    for band in bands:
        found: list[np.ndarray] = []
        for k in range(search.per_band):
            # Where feasible portfolios are rare (high-return bands) one
            # search can miss a proposal that exists (observed: 2 of 6 found
            # at 50k paths where a 3k-path run had found 4), so retry with
            # a bigger budget before concluding there are no more.
            for attempt in range(search.retries + 1):
                s_k = replace(search, generations=search.generations * 2 ** attempt)
                w, cost, p50, risk = search_band(space, world, spec, band, found, s_k, rng, seed, extra)
                if cost <= risk + 1e-9:
                    break
            if cost > risk + 1e-9:
                break
            found.append(w)
            prop = Proposal(band, k + 1, w, p50, risk)
            out.append(prop)
            if on_found:
                on_found(prop)
    return out


def search_frontier(
    space: list[dict],
    world: World,
    spec: EvalSpec,
    band: tuple[float, float],
    search: BandSearchSpec,
    loadings: np.ndarray,
    levels: list[float],
    rng: np.random.Generator,
    seed: int,
    extra: Optional[np.ndarray] = None,
    on_found=None,
) -> list[Proposal]:
    """Risk / diversification Pareto frontier inside one return band (epsilon constraint).

    First the least risky portfolio of the band with no floor, then, for each
    level in increasing order, the least risky one with
    ``effective_n_sources(W, loadings) >= level``. A level the previous point
    already meets is skipped (that point is optimal for it too), so every
    proposal is a distinct point of the frontier, with strictly more
    diversification and no less risk than the one before. The first level
    that cannot be met ends the band. ``Proposal.level`` is the floor used
    (``None`` for the unconstrained point); ``search.floors`` is replaced.
    """
    out: list[Proposal] = []
    last_div = -np.inf
    for k, level in enumerate([None] + sorted(levels)):
        if level is not None and last_div >= level - 1e-9:
            continue
        s_k = replace(search, floors=() if level is None else ((loadings, float(level)),))
        # a floor out of reach is the normal way a band's frontier ends: one retry, not the full set
        for attempt in range((search.retries if level is None else min(search.retries, 1)) + 1):
            s_a = replace(s_k, generations=search.generations * 2 ** attempt)
            w, cost, p50, risk = search_band(space, world, spec, band, [], s_a, rng, seed, extra)
            if cost <= risk + 1e-9:
                break
        if cost > risk + 1e-9:
            break
        last_div = float(effective_n_sources(w, loadings)[0])
        prop = Proposal(band, len(out) + 1, w, p50, risk, level)
        out.append(prop)
        if on_found:
            on_found(prop)
    return out


@dataclass
class FinalMetrics:
    ret_p50: np.ndarray          # (N,) real history, final fidelity
    ret_p5: np.ndarray
    max_dd: np.ndarray           # monthly resolution
    ce: np.ndarray               # (N,) CE at gamma=3, real history
    shrunk_p50: Optional[np.ndarray]
    resampled_p50: np.ndarray    # (B, N)
    resampled_dd: np.ndarray     # (B, N) block resolution
    ret_p1: Optional[np.ndarray] = None   # (N,) real history, final fidelity
    shrunk_p1: Optional[np.ndarray] = None
    resampled_p1: Optional[np.ndarray] = None   # (B, N)


def finalize(
    W: np.ndarray,
    worlds: dict[str, World],
    spec: EvalSpec,
    seed: int,
    resampled: list[World],
) -> FinalMetrics:
    """Re-measure proposals at final fidelity: fresh seed, monthly drawdowns,
    the ``shrunk`` world (neutral means) and many resampled histories."""
    W = np.atleast_2d(W)
    s3 = replace(spec, gammas=(3.0,))
    ev = evaluate(W, [worlds["hist"]], s3, seed, monthly=True)
    shr = shr1 = None
    if "shrunk" in worlds:
        es = evaluate(W, [worlds["shrunk"]], s3, seed + 1)
        shr, shr1 = es.ret_p50[0], es.ret_p1[0]
    rp, rd, r1 = [], [], []
    for b, h in enumerate(resampled):
        e = evaluate(W, [h], s3, seed + 17 * (b + 2))
        rp.append(e.ret_p50[0])
        rd.append(e.max_dd[0])
        r1.append(e.ret_p1[0])
    return FinalMetrics(ev.ret_p50[0], ev.ret_p5[0], ev.max_dd[0], ev.ce[0, 0], shr,
                        np.array(rp), np.array(rd), ev.ret_p1[0], shr1, np.array(r1))


def level_offset(
    space: list[dict],
    world: World,
    screen_spec: EvalSpec,
    screen_seed: int,
    final_spec: EvalSpec,
    final_seed: int,
    rng: np.random.Generator,
    n: int = 1000,
) -> float:
    """Median of ``ret_p50(final) - ret_p50(screen)`` over *n* sampled portfolios.

    With common random numbers every portfolio shares one set of block
    draws, so a lucky or unlucky draw shifts EVERY portfolio's median return
    by nearly the same amount (measured: 0.3-0.5pp at n_sim=800). Bands are
    defined on the final measurement, so the search must look for
    ``band - offset`` in its own screening draw, or proposals land outside
    their band once re-measured.
    """
    W = sample_mixed_portfolios(space, n, rng)
    a = evaluate(W, [world], screen_spec, screen_seed).ret_p50[0]
    b = evaluate(W, [world], final_spec, final_seed).ret_p50[0]
    return float(np.median(b - a))


def run_band(job: dict) -> list[Proposal]:
    """Multiprocessing entry point: one band, all its proposals.

    If ``job["progress"]`` is a path, one JSON line per proposal found is
    appended to it as soon as it is found (workers have no logging set up,
    and the parent only hears back when the whole band is done)."""
    import json
    import time
    import warnings
    warnings.filterwarnings("ignore")
    path = job.get("progress")

    def on_found(p: Proposal) -> None:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"band": list(p.band), "rank": p.rank, "level": p.level, "ret_p50": float(p.ret_p50),
                                "risk": float(p.risk), "t": time.time()}) + "\n")

    if job.get("frontier") is not None:
        loadings, levels = job["frontier"]
        return search_frontier(job["space"], job["world"], job["spec"], job["band"], job["search"],
                               loadings, levels, np.random.default_rng(job["rng_seed"]), job["seed"],
                               job.get("extra"), on_found=on_found if path else None)
    return search_all_bands(job["space"], job["world"], job["spec"], [job["band"]],
                            job["search"], np.random.default_rng(job["rng_seed"]),
                            job["seed"], job.get("extra"), on_found=on_found if path else None)


def run_band_indexed(job: dict) -> tuple[int, list[Proposal]]:
    """:func:`run_band` for ``imap_unordered``: returns ``(job["index"], proposals)``."""
    return job["index"], run_band(job)
