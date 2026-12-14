# Bootstrap Portfolio Simulator

A Monte-Carlo bootstrap framework for evaluating and optimising multi-asset portfolios, plus a
Tkinter desktop GUI. Simulate thousands of possible futures, compute risk/return metrics, find
Pareto-optimal allocations, and run a full life-strategy (accumulate → hold → withdraw)
projection with taxes and inflation.

[![tests](https://github.com/cpaulin94/bootstrap/actions/workflows/tests.yml/badge.svg)](https://github.com/cpaulin94/bootstrap/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> **About the data.** The real return series come from third-party sources (Curvo backtests,
> MSCI and BarclayHedge exports, justETF prices) that may not be redistributed, so this
> repository ships **no market data**. `scripts/make_synthetic_data.py` generates synthetic
> stand-ins with the same format and date windows, so everything runs out of the box.
> Results on synthetic data are meaningless as investment evidence. To rebuild the real
> dataset from your own downloads, see [`data/README.md`](data/README.md).
>
> Not investment advice.

---

## Repository structure

```
bootstrap/
│
├── engine/                        # Python package — all core logic lives here
│   ├── __init__.py                #   public API re-exports
│   ├── config.py                  #   single source of truth for ALL settings
│   ├── data.py                    #   portfolio CSV & return-data loading
│   ├── simulation.py              #   vectorised Monte-Carlo bootstrap
│   ├── metrics.py                 #   weight-based (Shannon entropy) + simulation-based metrics
│   ├── pareto.py                  #   N-dimensional Pareto frontier
│   ├── search.py                  #   random / grid portfolio samplers
│   ├── runner.py                  #   single + multi bootstrap orchestrators
│   ├── lifecycle.py               #   life-strategy simulator (accumulate/hold/withdraw + taxes)
│   ├── worlds.py                  #   research bot: hist / shrunk / views / regime worlds
│   ├── objective.py               #   research bot: CRRA certainty equivalent, robust score
│   ├── optimize.py                #   research bot: single-objective evolutionary search
│   ├── validate.py                #   research bot: baselines, equivalence set, PBO, tax cost
│   ├── research.py                #   research bot: per-iteration worker + convergence
│   ├── bands.py                   #   minimum-risk portfolios per return band (band_search)
│   ├── ledger.py                  #   results ledger: every portfolio found, one common measurement
│   └── runinfo.py                 #   reads run directories back for the research dashboard
│
├── gui.py                         # Tkinter desktop application (4 sections, see below)
├── main.py                        # Entry point — `uv run main.py`
│
├── scripts/                       # Thin CLI entry points
│   ├── make_synthetic_data.py     #   synthetic data/standard/ (no market data is shipped)
│   ├── preprocess.py              #   raw exports → standardised CSVs
│   ├── update_data.py             #   append recent months from public sources
│   ├── run_single.py              #   evaluate one portfolio
│   ├── run_multi.py               #   mass search (random / grid)
│   ├── research.py                #   long-running robust portfolio research bot
│   ├── band_search.py             #   several different minimum-risk portfolios per return band
│   └── ledger.py                  #   results ledger: harvest / verify / top / serve the dashboard
│
├── notebooks/                     # Interactive analysis
│   ├── single_bootstrap.ipynb     #   single portfolio plots
│   └── multi_bootstrap.ipynb      #   search results, Pareto, current-portfolio overlay
│
├── tests/                         # pytest suite for engine/
│
├── data/
│   ├── README.md                  # Data provenance and currency (read this before adding data)
│   ├── TER_table.csv              # Annual TER, asset TYPE, raw-source CURRENCY per ticker
│   ├── fx/EURUSD.csv              # ECB month-end EUR/USD, used to convert USD sources to EUR
│   ├── raw_*/                     # Your own raw downloads (git-ignored, not shipped)
│   └── standard/                  # Monthly returns, generated (git-ignored)
│
├── results/                       # Run output (git-ignored)
├── docs/design/                   # Design notes: evolutionary search, research bot
├── AUDIT.md                       # Numerical / methodological audit of the engine
│
├── search.csv                     # Search space (tickers + weight ranges)
├── sample_portfolio.csv           # Example portfolio definition
├── .portfolio_library.json        # Saved portfolios (GUI persistence, git-ignored)
├── .life_plans.json               # Saved life-strategy plans (GUI persistence, git-ignored)
└── README.md
```

### Design principles

- **`engine/` is a plain Python package** — no CLI, no I/O side-effects, no prints
  in the hot path. It can be imported by notebooks, CLI scripts, or the GUI without changes.
- **One config file** — `engine/config.py` holds every default. Override values there or pass
  them as function arguments.
- **Scripts are thin wrappers** — they parse CLI args and call `engine` functions.
- **The GUI contains no numerical logic** — every computation lives in `engine/`.

---

## Quick start

This project is managed with [uv](https://docs.astral.sh/uv/).

### 0. Install dependencies

```bash
uv sync
```

### 0b. Generate the data

```bash
uv run python scripts/make_synthetic_data.py      # synthetic data, runs everything
```

or, with the raw files downloaded as described in [`data/README.md`](data/README.md):

```bash
uv run scripts/preprocess.py                      # raw exports → data/standard/*.csv
uv run python scripts/update_data.py              # append recent months from public sources
```

### 1. Launch the GUI

```bash
uv run main.py
```

### 3. Run a single bootstrap (CLI)

```bash
uv run scripts/run_single.py sample_portfolio.csv
```

### 4. Run a multi-bootstrap search (CLI)

```bash
# Random search — 5 000 portfolios
uv run scripts/run_multi.py --random 5000

# Grid search — step size 0.10
uv run scripts/run_multi.py --grid 0.10

# Override simulation depth and parallelism
uv run scripts/run_multi.py --random 10000 --sims 500 --horizon 20 --jobs 8
```

Results → `results/multi_bootstrap_results.csv`.

### 5. Run the test suite

```bash
uv run python scripts/make_synthetic_data.py   # once, if data/standard/ is empty
uv run pytest
```

Tests that check `preprocess.py` against the original raw exports are skipped when those
files are not present.

---

## The GUI (`uv run main.py`)

Four sections:

1. **Portfolio Builder** — pick assets, set weights, inspect the correlation heatmap, save to
   the portfolio library.
2. **Space Explorer** — random/grid search over a weight simplex, Pareto frontier, interactive
   Plotly scatter (click a point to add it to the library).
3. **Single Bootstrap** — compare portfolios (fan chart, return distribution, percentile bars,
   volatility) or sweep block-size sensitivity.
4. **Life Strategy** — see below.

---

## Life Strategy Simulator

Answers: *"If I invest like this, contribute like this, and later withdraw like this, how does
it end?"*

You pick **one portfolio** from the library and define a **sequence of phases**:

- **Accumulate** — a monthly contribution (with an optional annual *real* growth rate, e.g. career
  progression), for N years.
- **Hold** — stay invested, no cash flow.
- **Withdraw** — a monthly **net** (after-tax) income taken out, for N years, in one of four
  styles (see below).

Plus optional **one-off lump sums** at any point in time (positive = inflow such as an
inheritance, negative = outflow such as a house purchase).

All amounts are entered in **today's euros**. Internally the simulator inflates every cash flow
to nominal terms and, on display, can deflate results back to today's euros — this is purely a
display choice and does not re-run the simulation.

### Sampling

Uses a **monthly block bootstrap** (`engine.simulation.sample_monthly_returns`): historical
returns are resampled in overlapping 12-month blocks (configurable) to preserve within-year
autocorrelation, while keeping every individual month available for applying cash flows.

### Capital-gains tax — average-cost method

Each simulation tracks two scalars per path: `V` (market value) and `B` (cost basis of capital
not yet sold). The latent-gain fraction is `u = max(0, 1 - B/V)`.

- **Contribution** `c`: `V += c`, `B += c` (untaxed, basis grows with what's paid in).
- **Net withdrawal** `w_net`: solve the gross-up `g = w_net / (1 - rate·u)` for the gross amount
  to sell, so that after tax the investor pockets exactly `w_net`. Then
  `B -= g·(B/V)` (pro-rata basis reduction, computed **before** updating `V`), `V -= g`, and
  `tax = rate·g·u`.
- **Exhaustion**: if `g > V`, sell everything (`g = V`), the investor receives
  `V·(1 - rate·u)` — less than requested — and the shortfall is recorded. `V` floors at 0 and
  stays there until a future contribution or lump sum.
- **Loss** (`V < B`, so `u = 0`): no tax on withdrawal, `g = w_net`.
- **Rebirth**: a lump sum after exhaustion resets `V = B = amount` — a fresh cost basis, no
  carried-over gain.

Loss carry-forward against future gains is **not** modelled (a documented simplification).

### Withdrawal styles — one of four per phase, re-evaluated every month

A WITHDRAW phase's monthly NET target is computed one of four ways
(`engine.lifecycle.WithdrawalStyle`). The first is deterministic — identical for every
simulation. The other three are **path-dependent**: the target itself differs simulation to
simulation, because it depends on how that particular simulated market behaved.

- **Fixed** — the target is `monthly_amount` (today's €), indexed to inflation exactly like an
  ACCUMULATE contribution. This is the only style available before this feature existed.
- **Drawdown-curtailed** — normally withdraws the FULL target, but cuts to a lower REDUCED floor
  in any month where that simulation's **market** (not the account balance — see below) is at or
  beyond a custom drawdown from its own historical peak. Re-evaluated every month (not committed
  for a year), and the cut is binary (no partial tapering). Drawdown uses the same peak-to-trough
  convention as `engine.metrics._drawdown_series`: `dd = (peak - value) / peak`, applied to a
  **cash-flow-neutral market index** — a running product of the sampled monthly returns alone,
  untouched by contributions, withdrawals, or lump sums — not to the account balance `V` itself.
  The cut applies when `dd >= threshold`. Both the full and reduced amounts grow together under
  the phase's real-growth rate.

  This is deliberate: `V`'s own peak is inflated by past contributions and eroded by past
  withdrawals, so a balance-based trigger fires from spending alone — even with the market flat
  or rising — and lets a prior ACCUMULATE phase's peak leak into a later WITHDRAW phase's
  baseline. The market-only index avoids both.
- **% of portfolio** — the NET target each month is `withdrawal_pct_per_month`% of that
  simulation's *current* portfolio value (before that month's withdrawal). The target scales
  automatically with the market — no separate inflation indexing applies, since it is already
  relative to a nominal quantity.
- **% of portfolio (ramp)** — same mechanic as "% of portfolio", except the rate itself moves in
  a straight line across the phase, from `withdrawal_pct_per_month` (first month) to
  `withdrawal_pct_end_per_month` (last month) — e.g. "0.05% of the portfolio in month 1, ramping
  up to 0.45% by month 240" over a 20-year phase. Either end can be the larger one — ramping down
  is just as valid as ramping up. The per-month rate is precomputed as
  `np.linspace(start, end, n_months)` in `engine.lifecycle._phase_schedule`; from there on it is
  resolved exactly like the constant-rate style (same internal style id — see
  `_WITHDRAWAL_STYLE_ID`), since by the time the month loop runs there is nothing left to
  distinguish "this month's rate" from a flat rate.

All four styles pass through the same tax gross-up (`apply_withdrawal`) — a drawdown-curtailed
or percentage target is just a different way of arriving at the `w_net` figure that function
grosses up; the tax mechanics don't change.

### Inflation

- Monthly factor: `infl_m = (1 + inflation_pct/100) ** (1/12)`.
- A cash flow entered as `today_amount` becomes, at month `m`,
  `today_amount * infl_m ** m` in nominal terms.
- Career-progression growth on contributions compounds **on top of** inflation, in annual steps:
  `contribution(m) = base_today * (1 + real_growth_pct/100) ** floor(months_into_phase/12)
  * infl_m ** m`.
- The historical return series is used as-is (nominal, as recorded); only cash flows are
  indexed to expected inflation, and only the *result* is deflated for display. This is the
  standard convention and is a deliberate simplification, not an oversight.

### Charts

Two panels, sharing an x-axis in years:

- **Wealth cloud + confidence bands** (top, `LineCollection` of up to 300 sampled paths, plus
  P1/P10/P50/P90/P99 bands, phase boundary markers, and lump-sum annotations). Governed by the
  "today's €" toggle — shows either nominal or real, one at a time.
- **Monthly cash flow** (bottom) — always shows **nominal and today's-€ together**, regardless of
  the toggle above, with a hatched wedge filled between the two: that wedge *is* inflation's
  effect on the cash flow, made visible rather than left to be inferred. For a constant
  today's-€ target (e.g. €2,000/month), the today's-€ line is flat while the nominal line climbs
  — the wedge widens over time. Withdrawals are drawn as a P10–P90 band around the nominal
  target (flat for a Fixed-style phase, genuinely spread for the path-dependent styles — that
  spread is the point: it shows how much a drawdown-curtailed or percentage strategy actually
  swings across simulations) plus the median *realised* withdrawal, which diverges from the
  target once a simulation's portfolio runs out of money.
- **Interactive cursor**: hover or click-lock a year to read exact wealth percentiles, this
  month's contribution/withdrawal (target and actual, in both currencies), cumulative totals to
  date, and the fraction of simulations already ruined at that point.

---

## Metrics

### Effective number of assets / types

Weight-based metrics (no bootstrap needed). Measure portfolio
diversification as the **effective count** of holdings — the perplexity
of the weight vector:

$$N_{\text{eff}} = \exp\left(-\sum_{w_i > 0} w_i \ln w_i\right)$$

- 1.0 = single asset
- exactly $k$ for $k$ equal-weighted assets
- between the two for anything concentrated — e.g. `[0.9, 0.05, 0.03, 0.02]`
  is "effectively 1.4 assets"

`effective_n_assets` applies this to the raw weight vector; `effective_n_types`
first aggregates weights by asset-class TYPE (from `TER_table.csv`), so two
equally-weighted STOCK tickers count as one type. Both are invariant to how
many zero-weight assets happen to pad the weight vector — unlike a
`ln(N)`-normalised entropy, which scores the SAME holdings differently
depending on the length of the container they're encoded in (see AUDIT.md
M12). Included automatically in `compute_metrics()` when weights (and,
for `effective_n_types`, tickers) are provided, and in every row of
multi-bootstrap results.

### Annualised return percentiles

Full-horizon annualised return $(V_{\text{final}})^{1/\text{years}} - 1$ per simulation.
Report P1, P5, P50, P95, P99 (configurable).

### Volatility at N-year windows

Standard deviation of N-year annualised returns **across simulations**.
Decreases with longer windows (time diversification).

### Max drawdown depth / length / MDA

Reported at the **bad percentile** — e.g. `BAD_PERCENTILE = 2` means the
98th percentile of per-simulation max drawdowns (worst 2%).

- **Depth**: deepest peak-to-trough loss
- **Length**: longest contiguous below-peak period (months)
- **MDA**: worst "damage dose" in equivalent months at 100% drawdown

---

## Pareto frontier

Identifies portfolios where no other is better on **all** objectives simultaneously.
Configure in `engine/config.py`:

```python
PARETO_METRICS = [
    {"name": "annualised_return_p50",  "direction": "maximize"},
    {"name": "annualised_return_p1",   "direction": "maximize"},
    {"name": "volatility_10y",         "direction": "minimize"},
    {"name": "max_dd_depth_p2",        "direction": "minimize"},
    # {"name": "effective_n_assets",   "direction": "maximize"},
]
```

This is also editable at runtime from the Space Explorer's **Pareto
Objectives** panel — a checkbox per metric `build_metric_list()` can
produce, defaulting to `PARETO_METRICS`'s current entries. The selection
drives both the diamond markers/line drawn on the chart AND (see below)
what an evolutionary search refines around; toggling a box invalidates
the cached frontier and, if results are already loaded, redraws
immediately.

---

## Search methods

Four ways to generate the candidate portfolios a multi-bootstrap search
evaluates (`engine/search.py`; selected via the Space Explorer's Search
Mode radio buttons or `run_multi_streaming(method=...)`):

- **`"mixed"`** (default) — a 40/40/20 blend of `sample_cdhr_portfolios`
  (uniform coverage of the whole constrained simplex), `sample_sparse_portfolios`
  (random-cardinality active subsets, for concentrated-in-a-few-assets
  corners) and `sample_vertex_portfolios` (the polytope's extreme points).
- **`"random"`** — box-uniform-then-normalise. Kept for reproducing old
  runs; concentrates mass near the box's centroid as the number of assets
  grows (see the function's docstring).
- **`"grid"`** — exhaustive enumeration at a fixed step size.
- **`"evolutionary"`** — see below.

### Evolutionary search

`run_evolutionary_streaming()` runs several GENERATIONS instead of one
flat batch: generation 0 explores with `sample_mixed_portfolios`, same as
the `"mixed"` method; every later generation spends most of its budget
refining AROUND the Pareto frontier accumulated so far instead of
sampling blind —

- **Crossover** (`crossover_portfolios`): each child is a random convex
  combination of two frontier portfolios. `{w: lo<=w<=hi, sum(w)=1}` is
  the intersection of a box and a hyperplane — both convex — so any
  convex combination of two feasible portfolios is itself feasible with
  **zero repair step**.
- **Local perturbation** (`local_perturb_portfolios`): a short
  coordinate-direction-hit-and-run walk *starting from* a frontier point
  instead of the box's centroid. Every intermediate state stays exactly
  feasible by construction; few steps stay close to the seed (a cooling
  schedule shortens the walk in later generations), many steps converge
  to the same distribution as sampling from scratch.
- **Fresh exploration** (`exploration_frac`, default 0.3 of each
  generation) — kept even in later generations so the search doesn't
  collapse onto whichever region generation 0 happened to find first.

Which frontier points get refined around is biased by NSGA-II **crowding
distance** (`engine.pareto.crowding_distance`): points in a sparse,
under-explored stretch of the frontier are picked more often than ones
already surrounded by close neighbours — pushing the frontier OUTWARD
across generations instead of just thickening one region.

`sim_seed` is fixed for the ENTIRE run (all generations share one
multiprocessing Pool, initialised once) — the same common-random-numbers
requirement as `run_multi_streaming` (see its docstring): without it,
comparing a generation-3 candidate's score against a generation-0
candidate's would be comparing Monte-Carlo luck, not portfolios.

Measured on this repo's real 15-asset search space, equal total budget,
5 generations: the evolutionary search's cumulative Pareto frontier is
**3–4x denser** than a single `"mixed"` batch at the same budget (e.g.
473 vs 128 non-dominated portfolios), and typically finds a better
worst-case (`annualised_return_p1`) extreme too — spending part of the
budget on refinement costs a small amount (~0.05–0.1pp, consistently
across seeds) on the single best-median-return (`annualised_return_p50`)
extreme specifically, since that tends to be a corner solution that raw
vertex-heavy exploration with the FULL budget finds slightly more
reliably than a budget split across generations. This is an inherent,
expected trade-off of multi-objective refinement (a dense, wide frontier)
versus single-objective extreme-seeking, not a bug — `exploration_frac`
is the knob to trade one for the other.

---

## Research bot (`scripts/research.py`)

The Space Explorer shows a Pareto cloud. The research bot answers a
different question: *which portfolio should I hold, given that 24 years of
data cannot tell most "good" portfolios apart?* Background and measurements
are in `docs/design/PLAN_RESEARCH_BOT.md`. In short:

1. Every candidate is scored by its **CRRA certainty equivalent** (one risk
   aversion knob, `--gammas`) in the **worst** of several worlds
   (`engine/worlds.py`): the history as-is; `shrunk`, where each asset's mean
   is re-centred on an equal-Sharpe prior (only volatility, correlations and
   tails are kept); `views`, the same with your per-asset priors (`--view
   GOLD=0.1`); and `regime`, where equity-up/down × bonds-up/down regimes are
   re-balanced.
2. **Resampled efficiency** (Michaud): every iteration re-optimises that score
   on a block-resampled alternative history. The **bagged** portfolio is the
   average of the optima. The run stops when every bagged weight's
   standard error is below `--converge-tol`, or when `--hours` runs out.
3. The report (`results/research/<name>/report.md`) re-scores the bagged
   portfolios, 1/N, inverse-vol, your `--current` portfolio and every
   library portfolio on many resampled histories. It keeps those within
   `--tolerance` of the best **expected** score and recommends the simplest
   of them. It also shows the tax cost of switching and a CSCV overfitting
   diagnostic.

```bash
caffeinate -i uv run scripts/research.py --hours 8 --view GOLD=0.1 --current my_portfolio --name overnight
```

Ctrl-C writes the report and exits. Re-running the same `--name` resumes.
`uv run scripts/research.py --help` lists every knob.

### Research panel and results ledger

`uv run main.py` → tab **5 RESEARCH** launches research and band-search runs
(as separate processes that survive closing the app), shows their state and
log, and opens the research dashboard in the browser:

- **Results**: every portfolio ever found (runs, band search, library,
  baselines), re-measured with one common protocol so they are comparable;
  a Pareto frontier on any metrics you pick, filters (e.g. `GOLD ≤ 15%`),
  the leaderboard, the equivalence set and the recommended portfolio.
- **Runs**: the anatomy of each run: data window and which asset sets
  it, worlds and regimes, limits vs where each iteration's optimum landed,
  convergence, score per iteration, how the bagged portfolio formed and the
  evolutionary search inside an iteration. Live while a run is going.

Headless: `uv run scripts/ledger.py verify`, `top --gamma 3`, `serve --open`.

### Minimum-risk portfolios per return band (`scripts/band_search.py`)

For each band of median 10-year return (default 6.0–9.0% in 0.5pp steps) the script finds
up to `--per-band` portfolios that minimise the worst-2% max drawdown (`--risk p5` minimises
the 5th-percentile return instead). Each one must differ from the others in its band by at
least `--min-turnover` of the portfolio. Proposals are then re-measured with a fresh seed,
monthly drawdowns, neutral expected returns and resampled histories. The search bands are
shifted by the measured screening-vs-final level offset (`engine.bands.level_offset`),
because with common random numbers one draw moves every portfolio's median by the same
0.2–0.5pp.

```bash
uv run scripts/band_search.py --cap GOLD=0.15 --cap BTOP50=0.15 --current my_portfolio --name bands
```

---

## Programmatic usage

The `engine` package is designed for direct import:

```python
from engine import run_bootstrap, load_portfolio_csv, effective_n_assets, compute_pareto
from engine import config as cfg

# single portfolio
portfolio = load_portfolio_csv("sample_portfolio.csv")
metrics = run_bootstrap(portfolio, n_sim=1000)
print(metrics["annualised_return_p50"], metrics["effective_n_assets"])

# multi-bootstrap
from engine import run_multi_bootstrap
csv_path = run_multi_bootstrap(method="random", n_portfolios=500, n_sim=200)

# fast repeated calls with preloaded data
from engine.data import preload_returns
from engine.runner import run_bootstrap_preloaded
tickers_sorted, ret_matrix = preload_returns(["MWEQ", "GOVH", "SP5A"])
result = run_bootstrap_preloaded(np.array([0.5, 0.3, 0.2]), ret_matrix)

# life-strategy simulation
from engine.data import load_all_returns
from engine.lifecycle import LifePlan, Phase, PhaseKind, LumpSum, simulate_life_strategy

weights, returns = load_all_returns({"MWEQ": 0.5, "GOVH": 0.3, "GOLD": 0.2})
plan = LifePlan(
    portfolio_name="my-plan",
    initial_capital=100_000,
    tax_rate_pct=26.0,
    inflation_pct=2.0,
    phases=[
        Phase(PhaseKind.ACCUMULATE, years=20, monthly_amount=1_000, real_growth_pct=3.0),
        Phase(PhaseKind.WITHDRAW, years=10, monthly_amount=1_500),
    ],
    lump_sums=[LumpSum(at_year=20, amount=150_000, label="inheritance")],
)
result = simulate_life_strategy(plan, weights, returns)
print(result.summary())
```

---

## Performance notes

- Data loaded once via `preload_returns()`, shared across workers
- Bootstrap fully vectorised (numpy matmul + cumprod)
- Multiprocessing distributes portfolios across all CPU cores
- Typical: **50–250 portfolios/second** (1 000 sims × 10y, 8 assets)
- Life-strategy: 5 000 sims × 30 years typically completes end-to-end in under 2 seconds

---

## Adding new assets

1. Export CSV from Curvo → `data/raw_curvo/{TICKER}.csv` (git-ignored; see `data/README.md`)
2. Add ticker + annual TER to `data/TER_table.csv`
3. Run `uv run scripts/preprocess.py`
4. Add ticker to `search.csv` with weight range

---

## Requirements

- Python ≥ 3.13
- numpy, pandas, matplotlib, plotly
- pytest (dev)

---

## Documentation

- [`AUDIT.md`](AUDIT.md) — mathematical and methodological audit of the engine, with every
  finding reproduced numerically and the fixes that followed.
- [`docs/design/`](docs/design/) — design notes for the search-space samplers and the
  research bot.
- [`CLAUDE.md`](CLAUDE.md) — conventions for working on the code base, including with
  AI coding assistants.

## License

[MIT](LICENSE) © 2026 Cesare Paulin
