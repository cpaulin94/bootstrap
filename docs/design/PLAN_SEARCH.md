# Design note — search-space sampling and the overlay "crimson star"

Date: 2026-08-25. Status: implemented (see `AUDIT.md`, rows M4 and M8).
Every number below was measured on this repository with the real data.

Two independent changes:

- **Part A** — a new sampler for the portfolio search space (`engine/search.py`).
- **Part B** — a correctness bug: the overlay star was not comparable with the cloud
  it was drawn on (`gui.py`).

Part B invalidated what the user saw on screen, so it was fixed first. Part A is a
coverage improvement.

---

# Part B — the crimson star lands outside the cloud

## B0. Symptom

A library portfolio shown as an overlay (crimson star) had `annualised_return_p50 ≈ 8.2%`.
A search in a very tight neighbourhood of that same portfolio (±0.1% per weight) produced a
cloud centred on `p50 ≈ 7.3%`, with a very different `annualised_return_p1`. The cloud
should have been centred **on** the star.

## B1. Diagnosis — dominant cause: `sim_seed` mismatch

Setup: a 12-asset library portfolio, a search space of ±0.1% around its weights,
400 portfolios, `n_sim=1000` (the default `cfg.N_SIMULATIONS`), `sim_seed=123`:

```
CLOUD (400 portfolios within ±0.1%, sim_seed=123)
  annualised_return_p50  mean=0.0739  sd=0.00003
  annualised_return_p1   mean=-0.0211 sd=0.0001
  volatility_10y         mean=0.0405  sd=0.00002

STAR with the SAME seed as the cloud (correct path)
  p50=0.0739 (+0.2 sd from centre)   p1=-0.0211 (-0.6 sd)   vol=0.0406 (+0.9 sd)   ✔

STAR with a DIFFERENT seed (stale cache / run_bootstrap branch with random_seed=None)
  seed=7    : p50=0.0743 ( +9.7 sd)  p1=-0.0270 (-51.2 sd)  vol=0.0418 (+31.1 sd)
  seed=99   : p50=0.0747 (+18.3 sd)  p1=-0.0263 (-45.1 sd)  vol=0.0413 (+18.1 sd)
  seed=2024 : p50=0.0766 (+56.2 sd)  p1=-0.0304 (-80.8 sd)  vol=0.0425 (+48.0 sd)
```

Why the effect is so large:

1. Since audit fix C3, **every** candidate in a run shares one `sim_seed` (common random
   numbers). This is correct and stays: it removes the *relative* Monte-Carlo noise between
   candidates.
2. Consequence: in a tight neighbourhood the cloud becomes **extremely compact**
   (sd of `p50` = 0.00003, i.e. 0.003 pp). No noise spreads it out any more.
3. But the shared seed adds a **common-mode** offset to the whole cloud: that single draw of
   historical blocks is more or less lucky. Measured on one portfolio, varying only
   `sim_seed`, at `n_sim=1000`:

   | metric | sd across seeds | spread (25 seeds) |
   |---|---|---|
   | `annualised_return_p50` | 0.0018 | **0.66 pp** |
   | `annualised_return_p1`  | 0.0040 | **1.96 pp** |
   | `volatility_10y`        | 0.0007 | 0.32 pp |

4. A star computed with a different seed therefore lands **tens of standard deviations**
   from the centre of the cloud — exactly the symptom. `p1` is hit hardest (1.96 pp spread).

## B2. Diagnosis — the structural defect that allowed the mismatch

`_compute_overlay_worker` (`gui.py`) had two branches:

- **correct branch** (`use_preloaded=True`): uses `self._last_data` and
  `np.random.default_rng(self._last_sim_seed)` — same data window, same draw as the cloud.
- **fallback branch**: `run_bootstrap(..., random_seed=None)` — a **random seed**, and data
  reloaded on the portfolio's own tickers only.

The fallback runs when no search has been run yet, or when `self._last_run_params != params`.

The defect was the **cache validity key**. `_recompute_selected_overlays` treated a cached
overlay as valid when `cached["params"] == params`, and `params` held only
`n_sim, horizon_years, block_size, date_start, date_end, independent`. It did not hold:

- **`sim_seed`** — so a star computed with a random seed stayed valid forever;
- **the search-space ticker set** — which fixes the historical window through date
  intersection;
- **which branch computed it** (preloaded or fallback).

Sequence that produced the bug, with unchanged GUI parameters:

1. The user ticks an overlay **before** running a search → fallback branch → a star with a
   random seed and its own tickers' data window.
2. The user runs a search with the same GUI parameters; `_last_run_params` is built from the
   same GUI variables, so it compares `==` to the cached dict.
3. At the end of the run the cache is considered valid and **not recomputed**: a stale star
   is drawn over a cloud computed with another seed and another window.

## B3. Secondary cause: the historical window

`preload_returns` intersects the dates of **all** search-space tickers, while `run_bootstrap`
intersects only the portfolio's. For the 12-asset portfolio vs the 15-asset `search.csv`:
305 → 292 months (BTOP50, WRDA, XDWS start later). Effect at equal seed: `p50 −0.07 pp`,
`p1 +0.40 pp`, `max_dd_depth_p2 −1.48 pp` — small on `p50`, **not** on `p1` and drawdown.
Fixed together with B2.

## B4. Fix

### B4.1 — A complete overlay cache key

A pure, module-level function (testable without Tk), `bootstrap_gui.assets.overlay_key`:

```python
def overlay_key(params: dict, sorted_tickers: list[str] | None,
                sim_seed: int | None) -> tuple:
    """The full identity of the context an overlay was computed in.

    Two overlays are comparable with the same cloud only if this key matches:
    simulation parameters are NOT enough, because the historical window (derived
    from the ticker set) and the Monte-Carlo draw (sim_seed) move the metrics more
    than the difference between neighbouring portfolios does.
    """
    return (
        tuple(sorted(params.items())),
        tuple(sorted_tickers) if sorted_tickers else None,
        sim_seed,
    )
```

The worker stores `cache_entry["key"]`; cache checks and the chart's drawing loop compare
`key`, not `params`. After every run, any star computed in a different context is recomputed.

### B4.2 — Never draw a non-comparable star as if it were comparable

An overlay from the fallback branch is still useful (where does this portfolio sit before
any search?) but cannot be overlaid on a cloud. It is stored with
`cache_entry["comparable"] = use_preloaded`; when `False` it is drawn as an **open, dimmed**
star (`marker_symbol="star-open"`) with a hover warning that it was computed on a different
data window and draw. As soon as a run completes, the key from B4.1 invalidates it and it is
recomputed as a full star. The fallback branch is kept.

### B4.3 — Make `sim_seed` visible

`sim_seed` sets the common-mode offset of the whole cloud, so the Space Explorer shows it in
the run log and in the chart subtitle (`sim_seed=<n> · n_sim=<n>`).

### B4.4 — Warn about low `n_sim`

At `n_sim=1000` the common-mode uncertainty on `annualised_return_p1` is ±2 pp (table in B1):
the **absolute level** of the cloud is unreliable at that resolution, even though comparisons
*between* portfolios are sound. A log warning is emitted when `n_sim < 5000`. The default
`cfg.N_SIMULATIONS` is unchanged: that is a cost/precision trade-off (5× run time) left to
the user.

## B5. The concept to keep in the code

Common random numbers are **correct** and stay. Their consequence is counter-intuitive:

> The shared `sim_seed` cancels the *relative* Monte-Carlo noise between candidates (what an
> honest Pareto front needs) but **not** the *absolute* noise: the whole cloud shifts as a
> block with the luck of that single draw. Comparing points from clouds with different seeds
> — or a star with a cloud — is therefore meaningless.

This paragraph lives in the docstring of `run_multi_streaming` and in `CLAUDE.md`
("Conventions").

## B6. Tests (headless)

1. `overlay_key` distinguishes `sim_seed`.
2. `overlay_key` distinguishes the ticker set (the regression test for this bug).
3. `overlay_key` is stable under dict ordering.
4. End-to-end (`tests/test_runner.py`): a ±0.1% space around a known portfolio, ~100
   candidates, `n_sim=500`, fixed `sim_seed`; `run_bootstrap_preloaded` on the same seed and
   the same data (captured via `on_data_ready`) lands within **3 sd** of the cloud mean on
   `annualised_return_p50`, `annualised_return_p1` and `volatility_10y`.
5. The same with a different seed lands **> 5 sd** away — documents why the fix exists and
   fails if common random numbers are ever removed.

---

# Part A — sampling the search space

## A0. Problem

`sample_random_portfolios` draws uniformly in the box and then **normalises**. Normalising is
averaging: by the CLT the variance of the sum scales as 1/k, so the cloud collapses onto the
barycentre, the more so the more assets there are. Measured on the real `search.csv`
(k=15, `lo=0`, `hi=0.30`, 20,000 draws):

| k | median max weight | median min weight | radius explored (fraction of max) |
|---|---|---|---|
| 5 | 0.318 | 0.064 | 0.237 |
| 10 | 0.182 | 0.014 | 0.184 |
| **15** | **0.125** | **0.006** | **0.150** |

With `hi=0.30`, the most concentrated of 20,000 draws reaches 0.263 and the 99th percentile
stops at 0.181. This samples a small ball around equal weight, not the polytope. It is audit
finding **M4**, where an earlier Dirichlet-based fix was rightly reverted (acceptance ~0% on
the narrow boxes used in practice). This design fixes it without reintroducing that problem.

The defect only bites with **wide** boxes (the real `search.csv` case). With 1-2 pp bands the
old sampler is effectively correct, because there the polytope *is* a small ball.

## A1. Measured gain

Equal budget — 1500 portfolios, same data, same `sim_seed`, `n_sim=300`:

| sampler | CAGR_p50 range | 10y vol range | best CAGR_p1 | Pareto points |
|---|---|---|---|---|
| old (box + normalise) | 1.91 pp | 2.19 pp | −2.23% | 15 |
| CDHR (exact uniform) | 2.74 pp | 3.13 pp | −1.83% | 20 |
| sparse (assets switched off) | 3.36 pp | 4.21 pp | **+1.62%** | 26 |
| mixed | 3.53 pp | 3.90 pp | +0.60% | 21 |

The number that matters: **the old sampler never finds a portfolio with a positive
1st-percentile CAGR**. They exist, and sparse sampling finds them, at identical cost.

## A2. `sample_cdhr_portfolios` — exact uniform on simplex ∩ box

Coordinate-direction hit-and-run (CDHR). The directions `e_i − e_j` span the affine hull of
the simplex, so the chain is irreducible on the polytope and its stationary distribution is
**uniform**. There is no rejection: each step samples the feasible interval directly.

```python
def sample_cdhr_portfolios(space, n, rng, n_steps=None):
    k = len(space)
    lo = np.array([s["lo"] for s in space]); hi = np.array([s["hi"] for s in space])
    # infeasible -> same contract as sample_random_portfolios: empty array + log.error
    if lo.sum() > 1 + 1e-9 or hi.sum() < 1 - 1e-9:
        return np.empty((0, k))
    if k == 1:
        return np.ones((n, 1))
    if n_steps is None:
        n_steps = max(200, 20 * k)

    r = 1.0 - lo.sum(); span = hi - lo
    W = np.tile(lo + r * span / span.sum(), (n, 1))   # feasible interior point
    rows = np.arange(n)
    for _ in range(n_steps):
        i = rng.integers(0, k, n)
        j = (i + 1 + rng.integers(0, k - 1, n)) % k   # j != i, uniform
        wi = W[rows, i]; wj = W[rows, j]
        t_lo = np.maximum(lo[i] - wi, wj - hi[j])
        t_hi = np.minimum(hi[i] - wi, wj - lo[j])
        t = t_lo + (t_hi - t_lo) * rng.random(n)
        W[rows, i] = wi + t
        W[rows, j] = wj - t
    return W
```

- The starting point `lo + r*(hi-lo)/sum(hi-lo)` is **always** feasible when the space is
  (`r ≤ sum(hi-lo)` guarantees `w_i ≤ hi_i`); no LP needed.
- `n` independent chains, `n_steps` steps each, fully vectorised: the Python loop runs over
  steps (bounded, ~300), never over samples.
- Measured: 20,000 samples × k=15 in **0.7 s**, **100%** acceptance.
- On the narrow box that broke Dirichlet (1-2 pp bands): Dirichlet accepts 0.0067%, CDHR
  100%, with bounds and `sum=1` verified. **This closes M4.**
- Rounding: re-normalising would break the bounds; the symmetric update (`w_j -= t` with the
  same `t`) keeps the sum exact up to negligible cancellation. Tests assert `atol=1e-9`.

## A3. `sample_sparse_portfolios` — switching assets off

1. **Eligible to switch off**: only assets with `lo == 0`. An asset with `lo > 0` is mandatory
   and is **always** in the support; otherwise bounds are violated.
2. **Minimum cardinality**: the support `S` must be able to sum to 1, i.e. `sum(hi[S]) >= 1`.
   With a uniform `hi = 0.30` at least `ceil(1/0.30) = 4` assets are needed. It is computed,
   not assumed: sort `hi` descending and take the shortest prefix summing to ≥ 1. (A first
   prototype drew supports of size 3 and produced weights up to 0.85, violating `hi=0.30`.)
3. **Cardinality distribution**: uniform on `[m_min, k]`. Small supports are not favoured:
   the variety of cardinalities is what gives coverage.
4. **Weights on the support**: the **CDHR core restricted to `S`**, not a Dirichlet with
   rejection. Exact, code reuse, and handles `lo > 0` natively.
5. The result is written into an `(n, k)` matrix of zeros.

Draws are **grouped by cardinality** (one vectorised CDHR call per `m`); a per-sample loop
took 6 s for 20,000 samples, the grouped version under 1 s.

## A4. `sample_vertex_portfolios` — the polytope's corners

For each row, draw a random linear objective `c ~ N(0, I)` and solve `max c·w` on
simplex ∩ box. The solution is exact and greedy:

```python
w = lo.copy(); r = 1 - lo.sum()
for i in np.argsort(-c):
    add = min(hi[i] - lo[i], r); w[i] += add; r -= add
```

This yields the **vertices** of the polytope — the extreme portfolios, where the Pareto front
typically lives. Vectorised with a row-wise `argsort` + `cumsum` + `clip`.

## A5. `sample_mixed_portfolios` — the user-facing method

Default blend: **40% CDHR, 40% sparse, 20% vertices**, as a module constant
(`MIXED_WEIGHTS = (0.4, 0.4, 0.2)`). Rows are concatenated and **shuffled**
(`rng.permutation`), otherwise the three blocks reach the workers in order and on-screen
progress shows three consecutive regimes instead of a cloud that grows uniformly.

## A6. Wiring

- `engine/search.py`: the three samplers + `sample_mixed_portfolios`, with the signature of
  `sample_random_portfolios` (`space, n, rng -> (n, k)`) and the **same contract on
  infeasible spaces** (empty array, `log.error`, never uninitialised `np.empty` rows).
- `engine/runner.py`: a `method == "mixed"` branch.
- `engine/config.py`: `SEARCH_METHOD` documents `"random" | "mixed" | "grid"`.
- `gui.py`: a "Mixed Search" radio button, the default search mode.
- `"random"` is kept, to reproduce old runs.

## A7. Tests (`tests/test_search.py`)

Contract tests are parametrised over every sampler.

1. `sum(axis=1) == 1` at `atol=1e-9`.
2. Bounds: `lo - 1e-9 <= w <= hi + 1e-9`.
3. Determinism: same seed → same array.
4. **M4 regression**: on a narrow-band space (`lo=0.29, hi=0.31` and similar, k=15) CDHR
   returns `n` full, valid rows.
5. Infeasible space (`sum(lo) > 1`, `sum(hi) < 1`): empty array, no exception, no
   uninitialised rows.
6. **CDHR uniformity**: on wide boxes the marginal of a weight matches the exact
   Beta(1, k−1) marginal of the uniform simplex.
7. **Coverage regression** (the point of the change): on k=15, `lo=0`, `hi=0.30`,
   `sample_mixed_portfolios` gives `percentile(max_weight, 99) > 0.25`, where
   `sample_random_portfolios` gives 0.181. A number, not "it's better".
8. **Sparse cardinality**: no row with fewer than `m_min` active assets; no `lo > 0` asset
   ever switched off.
9. `sample_mixed_portfolios` with small `n` (1, 2, 5) survives the rounding of the 40/40/20
   shares.

## A8. Out of scope

- `sample_grid_portfolios` and `sample_random_portfolios` are unchanged.
- No new dependencies: everything is numpy.
- A two-phase refinement (exploration → local perturbation around the Pareto front,
  NSGA-II style) is the natural next step — in 15 dimensions no sampling "fills" the space,
  and a 100k budget covers about 2 points per axis — but it touches `run_multi_streaming`
  and the GUI loop, so it is a separate change (it later became the evolutionary search in
  `engine/runner.py`).

## A9. A note on `type_entropy`

`cfg.PARETO_METRICS` maximises `type_entropy`. Sparse portfolios have low entropy by
construction: they do **not** dominate the front, they **extend** it towards the
concentrated side. That is intended, not a sign that the sampler is wrong, and must not be
"corrected" by balancing entropy inside the sampler.
