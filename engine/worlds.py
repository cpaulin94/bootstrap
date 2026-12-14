"""
engine.worlds — Alternative "worlds" a candidate portfolio is evaluated in.

Why this exists (docs/design/PLAN_RESEARCH_BOT.md, Part 1): the plain bootstrap assumes
the historical window IS the future. On this repo's data that window is
1999-2023, which starts at the equity peak and the gold trough, and a
CSCV test shows that ranking portfolios by in-sample return is mostly
noise (PBO ~0.8-0.9), while ranking by risk is stable. So instead of one
world we evaluate every candidate in several, each a different honest
answer to "what might the next 10 years look like":

``hist``
    The history as-is (the current Space Explorer's only world).
``shrunk``
    Each asset's returns are re-centred on a neutral prior mean
    (equal Sharpe ratio for every asset, Asness-Frazzini-Pedersen 2012
    style), keeping its volatility, correlations, autocorrelation and fat
    tails exactly. It encodes "I cannot know which asset will outperform",
    the Bayes-Stein / Black-Litterman insight that historical MEANS are
    the least reliable input (Chopra & Ziemba 1993).
``views``
    ``shrunk`` with per-asset Sharpe overrides, i.e. the investor's own
    views as an explicit prior (e.g. ``GOLD=0.1``), instead of excluding an
    asset by hand.
``regime``
    History as-is, but block starts are re-weighted toward giving each of
    four market-implied macro regimes (equity up/down x government bonds
    up/down, a price-based proxy for growth x inflation) the SAME
    probability. The future then does not inherit 1999-2023's particular
    regime mix, which was dominated by disinflation and falling rates.
    By default the weights are a 50/50 mix of uniform and fully balanced
    (``regime_mix``): in 1999-2023 the "stagflation" quadrant is
    essentially ONE episode (2022, 12 block starts out of 281), and full
    balancing would make a quarter of every simulated decade a replay of it.

All functions are pure numpy. A world is just a return matrix plus an
optional block-start sampling distribution, so every evaluator in
:mod:`engine.objective` handles all of them the same way.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

log = logging.getLogger("bootstrap.worlds")

REGIME_NAMES = (
    "equity+ bonds+ (disinflationary growth)",
    "equity+ bonds- (reflation / overheating)",
    "equity- bonds+ (deflationary bust)",
    "equity- bonds- (stagflation / rate shock)",
)

ALL_WORLDS = ("hist", "shrunk", "views", "regime")


@dataclass(frozen=True)
class World:
    """One evaluation world.

    returns     : (T, A) simple monthly returns, columns in ``tickers`` order.
    start_probs : sampling probability of each overlapping block start
                  (length ``T - block + 1``), or ``None`` for uniform.
    """
    name: str
    returns: np.ndarray
    start_probs: Optional[np.ndarray] = None
    description: str = ""
    info: dict = field(default_factory=dict)


# ═══════════════════════════════════════════════════════════════════════════
# Mean priors
# ═══════════════════════════════════════════════════════════════════════════

def equal_sharpe_prior(
    returns: np.ndarray,
    sharpe: float | np.ndarray = 0.3,
    rf: float = 0.02,
) -> np.ndarray:
    """Annual arithmetic expected return per asset under an equal-Sharpe prior:
    ``mu_a = rf + sharpe_a * vol_a``, with ``vol_a`` the asset's own historical
    annualised volatility. *sharpe* may be a scalar or a per-asset array
    (per-asset values are how views are expressed)."""
    vol = returns.std(axis=0, ddof=0) * np.sqrt(12.0)
    return rf + np.broadcast_to(np.asarray(sharpe, dtype=float), vol.shape) * vol


def recenter_means(
    returns: np.ndarray,
    target_annual_mean: np.ndarray,
    intensity: float = 1.0,
) -> np.ndarray:
    """Shift each column's arithmetic monthly mean toward ``target / 12``.

    ``intensity=1`` replaces the historical mean entirely, ``0`` leaves the
    history untouched, anything in between is a linear shrinkage. Only the
    MEAN changes: a constant shift per column leaves volatility,
    correlations, autocorrelation and every higher moment exactly as in
    the data.
    """
    if not 0.0 <= intensity <= 1.0:
        raise ValueError(f"intensity must be in [0, 1], got {intensity}")
    hist_mean = returns.mean(axis=0)
    target_m = np.asarray(target_annual_mean, dtype=float) / 12.0
    shifted = returns - intensity * (hist_mean - target_m)[None, :]
    if np.any(shifted <= -1.0):
        raise ValueError("Mean re-centering produced a monthly return <= -100%")
    return shifted


# ═══════════════════════════════════════════════════════════════════════════
# Regimes
# ═══════════════════════════════════════════════════════════════════════════

def _block_log_sum(x: np.ndarray, block: int) -> np.ndarray:
    """Sum of ``log1p(x)`` over every overlapping window of length *block*."""
    c = np.concatenate([[0.0], np.cumsum(np.log1p(x))])
    return c[block:] - c[:-block]


def regime_labels(
    returns: np.ndarray,
    equity_cols: list[int],
    bond_cols: list[int],
    block: int,
) -> np.ndarray:
    """Label each overlapping block start 0..3 (see ``REGIME_NAMES``).

    Growth proxy: an equal-weighted basket of *equity_cols* rose or fell
    over the block. Inflation/rates proxy: an equal-weighted basket of
    *bond_cols* (government bonds) rose or fell: bonds lose when yields
    rise, which in the data mostly means inflation surprises. Using prices
    instead of macro series keeps the repo free of external macro data,
    and prices are what actually hit the portfolio.
    """
    if not equity_cols or not bond_cols:
        raise ValueError("regime_labels needs at least one equity and one bond column")
    eq = returns[:, equity_cols].mean(axis=1)
    bd = returns[:, bond_cols].mean(axis=1)
    eq_up = _block_log_sum(eq, block) > 0
    bd_up = _block_log_sum(bd, block) > 0
    return np.where(eq_up, 0, 2) + np.where(bd_up, 0, 1)


def regime_balanced_probs(labels: np.ndarray, n_regimes: int = 4) -> np.ndarray:
    """Block-start probabilities giving every PRESENT regime equal total mass,
    spread uniformly over that regime's block starts."""
    counts = np.bincount(labels, minlength=n_regimes).astype(float)
    present = counts > 0
    per_block = np.where(present, 1.0 / (present.sum() * np.maximum(counts, 1.0)), 0.0)
    probs = per_block[labels]
    return probs / probs.sum()


# ═══════════════════════════════════════════════════════════════════════════
# History resampling (parameter uncertainty)
# ═══════════════════════════════════════════════════════════════════════════

def resample_history(
    returns: np.ndarray,
    rng: np.random.Generator,
    block: int = 24,
) -> np.ndarray:
    """A plausible ALTERNATIVE history of the same length: moving-block
    bootstrap of whole months (all assets together, so cross-asset
    correlation is kept). Re-optimising on many of these and averaging the
    optimal weights is Michaud's resampled efficiency. The spread of the
    optima is exactly the estimation error that the in-sample optimum hides."""
    T = returns.shape[0]
    if block > T:
        raise ValueError(f"history block {block} longer than history {T}")
    n_blocks = -(-T // block)
    starts = rng.integers(0, T - block + 1, size=n_blocks)
    idx = (starts[:, None] + np.arange(block)[None, :]).reshape(-1)[:T]
    return returns[idx]


# ═══════════════════════════════════════════════════════════════════════════
# Building the world set
# ═══════════════════════════════════════════════════════════════════════════

def build_worlds(
    returns: np.ndarray,
    tickers: list[str],
    block: int,
    *,
    types: Optional[dict[str, str]] = None,
    include: tuple[str, ...] = ALL_WORLDS,
    sharpe: float = 0.3,
    rf: float = 0.02,
    views: Optional[dict[str, float]] = None,
    shrink_intensity: float = 1.0,
    regime_mix: float = 0.5,
) -> list[World]:
    """Build the requested worlds from one history.

    *types* maps ticker -> asset-class TYPE (``TER_table.csv``). ``regime``
    uses the ``STOCK*`` types as the equity basket and ``BOND`` as the
    bond basket, and is skipped with a warning if either is missing.
    ``views`` is skipped when no view is given (it would equal ``shrunk``).
    ``regime_mix`` in [0, 1]: 0 = uniform block starts (same as ``hist``),
    1 = every regime exactly equally likely.
    """
    if not 0.0 <= regime_mix <= 1.0:
        raise ValueError(f"regime_mix must be in [0, 1], got {regime_mix}")
    unknown = set(include) - set(ALL_WORLDS)
    if unknown:
        raise ValueError(f"Unknown worlds {sorted(unknown)}; choose from {ALL_WORLDS}")
    views = {k.upper(): float(v) for k, v in (views or {}).items()}
    bad = set(views) - set(tickers)
    if bad:
        raise ValueError(f"Views on tickers outside the universe: {sorted(bad)}")

    worlds: list[World] = []
    if "hist" in include:
        worlds.append(World("hist", returns, None, "history as-is"))

    if "shrunk" in include:
        mu = equal_sharpe_prior(returns, sharpe, rf)
        worlds.append(World(
            "shrunk", recenter_means(returns, mu, shrink_intensity), None,
            f"means re-centred on equal Sharpe {sharpe:g} (rf {rf:.1%})",
            {"prior_annual_mean": dict(zip(tickers, np.round(mu, 5)))},
        ))

    if "views" in include and views:
        sh = np.array([views.get(t, sharpe) for t in tickers])
        mu = equal_sharpe_prior(returns, sh, rf)
        worlds.append(World(
            "views", recenter_means(returns, mu, shrink_intensity), None,
            "equal Sharpe with views " + ", ".join(f"{k}={v:g}" for k, v in views.items()),
            {"prior_annual_mean": dict(zip(tickers, np.round(mu, 5)))},
        ))

    if "regime" in include:
        types = types or {}
        eq = [i for i, t in enumerate(tickers) if types.get(t, "").startswith("STOCK")]
        bd = [i for i, t in enumerate(tickers) if types.get(t, "") == "BOND"]
        if not eq or not bd:
            log.warning("[WORLDS] 'regime' skipped: need STOCK and BOND tickers "
                        "(have equity=%s bond=%s)", eq, bd)
        else:
            labels = regime_labels(returns, eq, bd, block)
            counts = np.bincount(labels, minlength=4)
            probs = ((1.0 - regime_mix) / len(labels)
                     + regime_mix * regime_balanced_probs(labels))
            worlds.append(World(
                "regime", returns, probs,
                f"4 equity x bond regimes, {regime_mix:.0%} balanced",
                {"regime_block_counts": dict(zip(REGIME_NAMES, counts.tolist()))},
            ))
    return worlds
