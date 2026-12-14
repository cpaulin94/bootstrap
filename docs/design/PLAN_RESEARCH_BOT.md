# Design note — the 2026-09-23 audit and the robust portfolio "research bot"

Status: **implemented** (2026-09-23; 296 tests at the time, up from 249).

- Phase 0: F1 fixed (XDWS and BTOP50 converted to EUR; see `AUDIT.md` M13 and
  `data/README.md`). HPRD after April 2023 is extended with the H4Z7 ETF, so the common
  window reaches 2026-06 (330 months).
- Phases 1–4: `engine/worlds.py`, `objective.py`, `optimize.py`, `validate.py`, `research.py`
  and `scripts/research.py`. Differences from the plan below:
  - the `half_A`/`half_B` split-history worlds are not objective worlds (they make no sense
    on a resampled history); CSCV remains as a diagnostic in the report;
  - the regime world is a 50/50 blend of uniform and balanced regime sampling
    (`--regime-mix`), because 1999–2023 stagflation is effectively a single episode (2022);
  - equivalents are the portfolios whose **mean** score is within a tolerance of the best.
    A "P(≥ best) ≥ 10%" rule was tried and dropped: it let volatile portfolios through, such
    as a 52% gold one;
  - convergence is measured by the standard error of the bagged weights.
- GUI panel (2026-10-20): tab 5 (Research), a browser dashboard and the results ledger
  `results/ledger.json` (see `engine/ledger.py`).

All numbers below were measured on the real data (the 15-asset `search.csv` universe, common
window, after-TER returns) **before** the currency conversion of XDWS and BTOP50. Current
results come from the bot's report.

---

## Part 1 — Audit

### What is correct (verified)
The `AUDIT.md` fixes are in the code and covered by tests: date alignment (C1), month
labels (C2), common random numbers (C3), in-bounds samplers (M10), common window in Compare
(M11), invariant effective-N (M12). The sampler, evolutionary and Pareto code is clean.
**The problem is not a bug in the code; it is what is being asked of the data.**

### F1 [HIGH, data] — XDWS and BTOP50 are in USD, everything else in EUR
Curvo exports in EUR; the MSCI export (XDWS) and the BTOP50 index are in USD. Evidence in
months with large EUR/USD moves:

| month | EUR/USD | WRDA (EUR) | SP5A (EUR) | XDWS |
|---|---|---|---|---|
| 05/2010 | −7.5% | −2.2% | −0.4% | **−6.5%** |
| 03/2015 | −4% | +2.8% | +2.8% | **−2.7%** |

XDWS moves like a USD index. For a EUR investor in the unhedged ETF the actual return is
`(1+r_USD)·(1+Δfx)−1`. The long-run mean is not the issue (EUR/USD 1999 ≈ 2025);
**volatility and correlations** are: the dollar rallies in crises, so the USD series gives
XDWS a different crisis profile from the one a EUR investor experiences. XDWS appears in
almost every optimum found (see F4), so the effect on the search is not marginal.
BTOP50 also includes the USD T-bill return (collateral): a EUR-hedged share class returns
roughly `BTOP50 − (r_USD − r_EUR)`, and a 0.50% TER is applied on top of an index that is
already net of fees (caveat §5.4 in `AUDIT.md`).
**Fix:** monthly ECB EUR/USD series (synthetic ECU/DEM before 1999), conversion in
`preprocess.py`, regenerate `data/standard/XDWS.csv`; for BTOP50 choose "unhedged" or
"hedged" (subtracting the short-rate differential).

### F2 [HIGH, method] — The search sees one period, Jan 1999 → Apr 2023, with a start-date bias
The 15 assets' common window is **292 months, 1999-01 → 2023-04** (starts with XDWS, ends
with HPRD). It is an unlucky start for equities and a lucky one for gold:

| asset | full-history CAGR | window CAGR | 1999–2011 | 2011–2023 |
|---|---|---|---|---|
| GOLD | 7.0% (since 1979) | **8.4% (the best)** | 12.3% | 4.7% |
| WRDA | 10.2% (since 1979) | 5.7% | 1.5% | 10.2% |
| SP5A | 11.0% (since 1992) | 7.4% | **1.1%** | 14.2% |
| GOVH | 5.3% (since 1985) | 2.7% | 4.2% | 1.3% |

Gold 1979–1998: **+1.9%/year nominal** (negative in real terms). Inside the window gold is
the highest-returning asset **and** has ~0 correlation with everything else: any optimiser
overweights it. The suspected "overfitting on gold" is measurable, and is mostly a start-date
effect. HPRD (ending 2023-04) also cuts 25+ months of data from *every* search.

### F3 [HIGH, method] — Selecting on return overfits; selecting on risk does not
CSCV / Probability of Backtest Overfitting (Bailey, Borwein, López de Prado, Zhu 2017):
292 months in 12 blocks, all 924 half in-sample / half out-of-sample combinations. Take the
in-sample best and see where it lands out of sample.

| selection criterion | pool | PBO | median OOS percentile of the IS winner |
|---|---|---|---|
| CAGR | 3000 random | **0.81** | 9th |
| CAGR | saved library (117) | **0.92** | 6th |
| Sharpe | 3000 random | 0.29 | 86th |
| CAGR / maxDD | 3000 random | **0.08** | 99th |
| CAGR / maxDD | saved library | 0.23 | 97th |

The portfolio with the highest in-sample CAGR usually ends up **in the worst 10%** out of
sample (the assets that win in one half lose in the other: see the F2 table). Risk
(volatility, drawdown, correlations) persists instead. This is the classic Chopra & Ziemba
(1993) result: errors in the means cost about 10× errors in the variances.

### F4 [MEDIUM] — The saved portfolios are statistically indistinguishable
Block bootstrap (24-month blocks, 2000 alternative histories) of the annual log-growth
difference against `my_portfolio`:

- the library's top 12: +0.27 to +0.50 pp, with **90% intervals of about ±1 pp**, all
  straddling zero;
- P(being the best in the library): `my_portfolio` 0%; only 7 of 117 portfolios exceed 1%;
  the most frequent "winner" (48%) is a 52/48 gold/staples portfolio — a two-asset corner
  solution, the typical symptom of estimation error;
- a 73/27 ACWI/bonds portfolio is the only one clearly worse *in this window* (−1.8 pp,
  interval [−3.4, −0.4]), but over the long history (F2) that changes.

With any expected-utility (CRRA) optimiser the solutions end up on the **corners**
(30/30/30/10 = the caps in `search.csv`): Michaud's (1989) "error maximisation". The caps,
not the data, determine the result.

### F5 [LOW]
- In multi-hour runs the evolutionary search optimises against **one** `sim_seed`: over time
  it overfits that specific draw. Finalists must always be re-scored with a fresh seed.
- The simulation assumes monthly rebalancing with no costs or taxes. Switching away from a
  held portfolio **realises capital gains (taxed at 26% in Italy)**: a switch is only worth it
  if the robust improvement exceeds that cost.

---

## Part 2 — Why a 5-objective Pareto search does not converge to a decision

1. **A 5-objective Pareto frontier has no answer.** With hundreds of non-dominated points no
   algorithm can pick one without a *utility function* (how much return to give up for how
   much drawdown). Without one, that function is applied by eye, one portfolio at a time.
2. **The differences being chased are below the noise floor.** With 24 years of data the
   standard error of an asset's mean return is about ±2%/year (`AUDIT.md` §5.1). Monte-Carlo
   noise (`n_sim`) can be driven to zero with compute; estimation error cannot.
3. **More compute on the same window does not help.** Compute should buy *robustness* (many
   plausible worlds), not *precision* in a single one.

---

## Part 3 — Literature and quant practice (in brief)

- **Shrinking the means**: Jorion 1986 (Bayes-Stein), Black-Litterman 1992 ("views", e.g.
  "gold returns roughly inflation"). Historical means are the least reliable input.
- **Resampled efficiency / bagging**: Michaud 1998. Optimise on many resampled histories and
  average the optimal weights: no corner solutions, stable weights.
- **1/N as a baseline**: DeMiguel, Garlappi, Uppal 2009. Most optimisers do not beat equal
  weight out of sample. Every candidate is compared against 1/N.
- **Anti-overfitting validation**: CSCV/PBO and the Deflated Sharpe ratio (Bailey & López de
  Prado); HRP (López de Prado 2016) as another robust baseline.
- **Economic regimes**: the four-regime growth × inflation framework (All Weather / risk
  parity; Asness, Frazzini, Pedersen 2012 on "equal Sharpe"). Neville, Van Hemert et al. 2021
  ("The Best Strategies for Inflationary Times"): in inflationary regimes equities and nominal
  bonds suffer, trend-following (CTAs) works, gold partly. The stock-bond correlation was
  negative from about 2000 to 2021 and **positive before and since 2022**: the 1999–2023
  window overstates the protection GOVH offers.
- **Choosing among equivalents**: Model Confidence Set (Hansen, Lunde, Nason 2011). Find the
  set of portfolios indistinguishable from the best, then choose within it by parsimony
  (fewer assets, lower TER, less turnover from the current holdings).
- **Utility**: the CRRA certainty equivalent, `CE = (E[W^(1−γ)])^(1/(1−γ))`, computed
  directly from the bootstrap paths. One number with one knob (γ) instead of five axes.

A first look on 20,000 candidates (10-year CE, 12-month blocks):

| world | γ | optimum | gold weight in the top 200 |
|---|---|---|---|
| history as is | 2 | GOLD 52 / XDWS 48 | 29% |
| "equal-Sharpe 0.3" means | 2 | GOLD 52 / XDWS 48 | 29% |
| equal-Sharpe, **gold 0.1** | 2 | BTOP50/SP5A/XDWS 30, PRAM 10 | **1%** |

Expressing a view on gold as an *explicit prior* moves the optimum from about 30% gold to
about 0%, without excluding it by hand. All solutions still sit on the corners, which is
why bagging and validation are needed.

---

## Part 4 — Research strategy

### Phase 0 — Data (prerequisite)
1. EUR/USD conversion of XDWS (and the hedged/unhedged choice for BTOP50) → F1.
2. Extend HPRD beyond 2023-04, or drop it from the universe.
3. (Optional, high value) extend backwards with MSCI indices for XDWS (Consumer Staples),
   IWVL (Value) and IWMO (Momentum). Every pre-1999 year recovered is worth more than any
   amount of compute.

### Phase 1 — Evaluation "worlds" (`engine/worlds.py`)
Every candidate is evaluated in K worlds, with common random numbers *per world*:

| world | what it represents | how |
|---|---|---|
| `hist` | history as is | the current matrix |
| `shrunk` | "no idea which asset will return most" | de-meaned returns + an equal-Sharpe prior (keeps vol, correlations, tails) |
| `views` | explicit beliefs | like `shrunk`, with a configurable per-asset Sharpe (gold 0.1, …) |
| `half_A` / `half_B` | regime change | bootstrap on 1999–2011 only / 2011–2023 only |
| `regime_balanced` | economic regimes | blocks classified into 4 regimes (equity sign × stock-bond co-movement) and sampled equiprobably, so the future does not inherit the 1999–2023 regime mix |

### Phase 2 — One robust objective (`engine/objective.py`)
`score = min over worlds (or mean of the 2 worst) of CE_γ`, subject to optional hard
constraints (`max_dd_p2 ≤ X`, `gold_weight ≤ Y`, `n_assets ≤ Z`). The Pareto view stays for
visualisation, but the score makes the choice.

### Phase 3 — The bot (`scripts/research.py`, headless, resumable)
An outer **resampled-efficiency** loop. It naturally consumes hours and has a clear stopping
rule:
```
for b = 1, 2, 3, … (indefinitely or until convergence):
    history_b = block bootstrap of the 292 months (24m blocks)   ← parameter uncertainty
    worlds_b  = build_worlds(history_b)
    w*_b      = evolutionary search (existing operators) maximising the score on worlds_b,
                at increasing fidelity: n_sim 500 → 5k → 20k (successive halving)
    store w*_b in SQLite
    w_bag     = mean of w*_1..b ; if ‖Δw_bag‖ < 0.5pp for 20 iterations → converged
```
- One multiprocessing pool for the whole run; `caffeinate -i`; checkpoint after every `b`;
  restart from SQLite.
- Every N iterations, regenerate a report with bagged weights ± spread, convergence and the
  comparison with the baselines.

### Phase 4 — Validation and decision (`engine/validate.py`)
1. Baselines: 1/N, 73/27 ACWI/bonds, the current portfolio, HRP, risk parity.
2. Finalists = the bagged portfolio + the top scorers, **re-scored with a never-used
   `sim_seed`**.
3. CSCV/PBO on the finalists; they must beat the baselines.
4. Model Confidence Set → the set of equivalents.
5. Decision rule: pick the simplest portfolio in the set. Switch away from the current
   portfolio only if `robust ΔCE > tax cost of the switch`. In practice this often means
   "drift towards it with new contributions", which costs no tax.

### Principles
- Do not exclude gold by hand: express it as a view (`views`) and let the score decide.
- Do not raise the caps to 1.0 without bagging: the solutions would go to the extreme corners.
- Never compare scores computed with different `sim_seed`s or worlds (same rule as in
  `CLAUDE.md`).
