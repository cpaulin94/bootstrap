#!/usr/bin/env python3
"""
Robust portfolio research bot — runs for hours, converges to ONE answer.

What it does (docs/design/PLAN_RESEARCH_BOT.md, Parts 3-4):

  for b = 0, 1, 2, ...   (in parallel, one iteration per worker)
      history_b = the real history (b = 0) or a block-resampled alternative (b >= 1)
      worlds_b  = hist / shrunk / views / regime built from history_b
      w*_b      = evolutionary search maximising the robust CRRA certainty
                  equivalent (worst world), one optimum per gamma, finalists
                  re-scored with more simulations and a fresh seed
      store w*_b; bagged portfolio = mean of all w*_b   (Michaud resampling)
  until the bagged weights stop moving, or the time budget runs out.

Every --report-every minutes (and at the end) it writes report.md. The report
re-scores the bagged portfolios, baselines (1/N, inverse-vol), your current
portfolio and every library portfolio on many resampled histories, then
reports the set of statistically equivalent portfolios, a recommendation
(the simplest portfolio in that set), the tax cost of switching and the
CSCV overfitting probability.

Usage (keep the Mac awake with caffeinate):

    caffeinate -i uv run scripts/research.py --hours 8 --view GOLD=0.1 \\
        --current my_portfolio --name overnight

Ctrl-C stops cleanly and still writes the report. Re-running with the same
--name resumes (same settings required; --fresh starts over).
"""

from __future__ import annotations

import os

# One BLAS thread per process: parallelism comes from the worker pool, and
# oversubscribing BLAS threads on top of it only slows everything down.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import hashlib
import json
import logging
import sqlite3
import sys
import time
from dataclasses import asdict
from multiprocessing import Pool, cpu_count

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import config as cfg
from engine.data import load_type_map, preload_returns
from engine.objective import EvalSpec, ce_lognormal, evaluate
from engine.optimize import SearchSpec
from engine.search import load_search_space
from engine.validate import (
    baseline_portfolios, breakeven_years, equivalence_set, pbo_cscv,
    resampled_scores, round_portfolio, simplicity_key, switch_cost,
)
from engine.research import (
    bagged_standard_error, init_worker, make_builder, run_iteration,
)
from engine.runinfo import write_status

log = logging.getLogger("bootstrap.research")
LIBRARY_FILE = os.path.join(cfg.BASE_DIR, ".portfolio_library.json")


# ═══════════════════════════════════════════════════════════════════════════
# Context shared with workers
# ═══════════════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════════════
# Storage
# ═══════════════════════════════════════════════════════════════════════════

class Store:
    def __init__(self, path: str, config_hash: str, config: dict, fresh: bool):
        if fresh and os.path.exists(path):
            os.remove(path)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS iterations (b INTEGER PRIMARY KEY, "
                        "result TEXT, finished REAL)")
        row = self.db.execute("SELECT value FROM meta WHERE key='config_hash'").fetchone()
        if row and row[0] != config_hash:
            raise SystemExit(
                "This run name already exists with DIFFERENT settings; results would "
                "not be comparable. Use a new --name, or --fresh to discard it.")
        if not row:
            self.db.execute("INSERT INTO meta VALUES ('config_hash', ?)", (config_hash,))
            self.db.execute("INSERT INTO meta VALUES ('config', ?)", (json.dumps(config),))
            self.db.commit()

    def set_args(self, args: dict) -> None:
        """The CLI arguments of the latest (re)start, for viewers. Not part of
        the config hash: time budget or report settings may change on resume."""
        self.db.execute("INSERT OR REPLACE INTO meta VALUES ('args', ?)", (json.dumps(args),))
        self.db.commit()

    def add(self, res: dict) -> None:
        self.db.execute("INSERT OR REPLACE INTO iterations VALUES (?, ?, ?)",
                        (res["b"], json.dumps(res), time.time()))
        self.db.commit()

    def results(self) -> list[dict]:
        return [json.loads(r[0]) for r in
                self.db.execute("SELECT result FROM iterations ORDER BY b")]

    def done_bs(self) -> set[int]:
        return {r[0] for r in self.db.execute("SELECT b FROM iterations")}


# ═══════════════════════════════════════════════════════════════════════════
# Report
# ═══════════════════════════════════════════════════════════════════════════

def _fmt_w(w: np.ndarray, tickers: list[str], min_w: float = 0.005) -> str:
    return ", ".join(f"{tickers[j]} {w[j]:.0%}" for j in np.argsort(-w) if w[j] >= min_w)


def _current_index(names: list[str], current: str) -> int:
    return next(i for i, n in enumerate(names) if n.startswith(f"CURRENT {current}"))


def _pct(x: float) -> str:
    return f"{x * 100:+.2f}%" if np.isfinite(x) else "n/a"


def write_report(ctx: dict, args, store: Store, out_dir: str, status: str) -> None:
    results = store.results()
    if not results:
        return
    t0 = time.perf_counter()
    tickers, spec = ctx["tickers"], ctx["spec"]
    gammas = spec.gammas
    lo, hi = ctx["lo"], ctx["hi"]
    build = make_builder(ctx)
    real_worlds = build(ctx["returns"])

    W_iter = np.array([r["weights"] for r in results])          # (n_it, n_g, A)
    bag = W_iter.mean(axis=0)
    bag_sd = W_iter.std(axis=0)
    point = next((np.array(r["weights"]) for r in results if r["b"] == 0), None)

    # ── candidate set ─────────────────────────────────────────────────────
    cands: dict[str, np.ndarray] = {}
    for g, gam in enumerate(gammas):
        cands[f"bagged γ={gam:g}"] = bag[g]
        cands[f"bagged γ={gam:g} (rounded)"] = round_portfolio(bag[g], lo, hi)
        if point is not None:
            cands[f"point optimum γ={gam:g} (real history)"] = point[g]
    for k, v in ctx["baselines"].items():
        cands[f"baseline {k}"] = v
    if ctx["current_name"]:
        cands[f"CURRENT {ctx['current_name']}"] = ctx["current"]
    for k, v in ctx["library"].items():
        cands.setdefault(f"library: {k}", v)
    C = np.array(list(cands.values()))
    # Library / current portfolios may break this run's bounds (e.g. --cap):
    # they stay in the tables for comparison but can never be recommended.
    feasible = np.all((C >= lo - 1e-9) & (C <= hi + 1e-9), axis=1)
    names = [n if ok else f"{n} ⚠ outside bounds" for n, ok in zip(cands, feasible)]

    # ── scores on the real history (final fidelity, fresh seed) ────────────
    rep_seed = ctx["seed"] + 999_331
    spec_final = EvalSpec(**{**asdict(spec), "n_sim": ctx["search"].n_sim_final})
    ev = evaluate(C, real_worlds, spec_final, rep_seed)
    headline = [i for i, n in enumerate(names) if not n.startswith("library")]
    ev_m = evaluate(C[headline], real_worlds, spec_final, rep_seed, monthly=True)

    # ── parameter uncertainty: resampled histories ─────────────────────────
    spec_val = EvalSpec(**{**asdict(spec), "n_sim": args.val_n_sim})
    S = resampled_scores(C, ctx["returns"], build, spec_val, args.val_histories,
                         seed=ctx["seed"] + 424_242, history_block=args.history_block)

    ter = ctx["ter"]
    cur = ctx["current"]
    S_rec = np.where(feasible[None, None, :], S, -np.inf)   # choice restricted to feasible
    L = []
    L.append("# Robust portfolio research report\n")
    L.append(f"_Status: **{status}** · updated {time.strftime('%Y-%m-%d %H:%M')} · "
             f"{len(results)} iterations · run `{args.name}`_\n")
    L.append("## Settings\n")
    L.append(f"- Universe ({len(tickers)}): {', '.join(tickers)}")
    L.append(f"- Common historical window: **{ctx['window'][0]} → {ctx['window'][1]}** "
             f"({ctx['returns'].shape[0]} months)")
    L.append(f"- Horizon {spec.horizon_years} years, {spec.block}-month blocks, "
             f"histories resampled in {args.history_block}-month blocks")
    L.append(f"- γ (risk aversion): {', '.join(f'{g:g}' for g in gammas)} · "
             f"aggregation across worlds: **{spec.aggregate}**"
             + (f" · drawdown limit p{spec.dd_pct:g}: {spec.dd_limit:.0%}" if spec.dd_limit else ""))
    L.append("- Worlds:")
    for w in real_worlds:
        extra = ""
        if "regime_block_counts" in w.info:
            extra = " — blocks per regime: " + "; ".join(
                f"{k}: {v}" for k, v in w.info["regime_block_counts"].items())
        L.append(f"  - `{w.name}`: {w.description}{extra}")
    gap = bagged_standard_error(results)
    L.append("- Convergence: max standard error of the bagged weights = "
             + (f"**±{gap * 100:.2f} pp**" if np.isfinite(gap) else "n/a")
             + f" (threshold {args.converge_tol * 100:.1f} pp)")
    L.append(f"- Equivalents: mean score within **{args.tolerance * 100:.2f} pp/year** of the best, "
             f"over {args.val_histories} resampled histories\n")

    L.append("## How to read it\n")
    L.append("- **CE (certainty equivalent)**: the *guaranteed* annual return you would consider "
             "equivalent to the risky distribution. The higher γ, the more the bad scenarios count.")
    L.append("- **score** = CE in the worst world. This is what is maximised.")
    L.append("- **mean score**: the score averaged over many plausible alternative histories "
             "(parameter uncertainty). This is what the choice is based on. The **equivalents** are "
             "the portfolios within the tolerance of the best: the difference is too small to matter, "
             "so the simplest one is taken (fewer assets, lower TER, less turnover from the current "
             "portfolio).")
    L.append("- **P(≥ best)**: in how many alternative histories the portfolio beats the best one. "
             "Indicative only: a very volatile portfolio can win sometimes "
             "and still lose on average.")
    L.append("- **Bagged portfolio**: the mean of the optima found on all resampled histories. "
             "It tends to be stable and diversified, unlike the point optimum, "
             "which ends up on the corners.\n")

    # ── "which gamma are you?" — outcomes of each gamma's recommendation ──
    recs = []
    for g in range(len(gammas)):
        _, _, mask_g = equivalence_set(S_rec[:, g, :], tolerance=args.tolerance)
        recs.append(min(np.flatnonzero(mask_g), key=lambda i: simplicity_key(C[i], ter, cur)))
    L.append("## Choose your γ\n")
    L.append("Each γ has its own recommended portfolio. Pick the row whose scenarios "
             "(real history, 10 years, nominal EUR) would let you sleep at night:\n")
    L.append("| γ | recommended | median annual return | worst 5% (annual return) | "
             "max drawdown in the worst 2% |")
    L.append("|---|---|---|---|---|")
    rows = [(f"{gam:g}", recs[g]) for g, gam in enumerate(gammas)]
    if ctx["current_name"]:
        rows.append(("(current)", _current_index(names, ctx["current_name"])))
    for lab, i in rows:
        dd = ev_m.max_dd[0, headline.index(i)] if i in headline else ev.max_dd[0, i]
        L.append(f"| {lab} | {names[i]}: {_fmt_w(C[i], tickers, 0.02)} | {_pct(ev.ret_p50[0, i])} | "
                 f"{_pct(ev.ret_p5[0, i])} | {dd:.0%} |")
    L.append("")

    for g, gam in enumerate(gammas):
        Sg = S[:, g, :]
        _, p, _ = equivalence_set(Sg, tolerance=args.tolerance)
        _, _, mask = equivalence_set(S_rec[:, g, :], tolerance=args.tolerance)
        rec = recs[g]
        L.append(f"## γ = {gam:g}\n")
        L.append(f"**Recommended (the simplest of the equivalents): {names[rec]}**  \n"
                 f"{_fmt_w(C[rec], tickers)}\n")
        L.append("Bagged weights ± spread across iterations: "
                 + ", ".join(f"{tickers[j]} {bag[g, j]:.1%}±{bag_sd[g, j]:.1%}"
                             for j in np.argsort(-bag[g]) if bag[g, j] >= 0.005) + "\n")

        order = sorted(range(len(names)), key=lambda i: -Sg[:, i].mean())
        show = [i for i in order if i in headline or mask[i]][:25]
        wn = ev.world_names
        L.append("| portfolio | mean score (resampled) | P(≥ best) | real-history score | "
                 + " | ".join(f"CE {w}" for w in wn) + " | p5 return (hist) | maxDD p2 (hist, monthly) | assets ≥2% |")
        L.append("|" + "---|" * (7 + len(wn)))
        for i in show:
            dd = ev_m.max_dd[0, headline.index(i)] if i in headline else ev.max_dd[0, i]
            L.append(
                f"| {'**' if i == rec else ''}{names[i]}{'**' if i == rec else ''} | "
                f"{_pct(Sg[:, i].mean())} | {p[i]:.0%} | {_pct(ev.score[g, i])} | "
                + " | ".join(_pct(ev.ce[k, g, i]) for k in range(len(wn)))
                + f" | {_pct(ev.ret_p5[0, i])} | {dd:.1%}{'' if i in headline else '*'} | "
                f"{int((C[i] >= 0.02).sum())} |")
        L.append(f"\n_{int(mask.sum())} equivalent portfolios out of {len(names)} candidates. "
                 "* = drawdown measured at block ends (an underestimate).\n_")

        if ctx["current_name"]:
            ic = _current_index(names, ctx["current_name"])
            gain = float(np.mean(Sg[:, rec] - Sg[:, ic]))
            turn, tax = switch_cost(cur, C[rec], args.gain_fraction)
            L.append(f"**Switching from {ctx['current_name']}**: mean gain {_pct(gain)} a year "
                     f"(P that the current portfolio is at least as good: {p[ic]:.0%}"
                     f"{', already among the equivalents' if mask[ic] else ''}). "
                     f"Turnover {turn:.0%}; tax from selling everything now ≈ {tax:.2%} of assets "
                     f"(with unrealised gains at {args.gain_fraction:.0%}) → recovered in "
                     f"{breakeven_years(gain, tax):.1f} years. Getting there with new contributions "
                     "costs no tax.\n")

        # CSCV on the candidate pool + every iteration's optimum
        pool = np.vstack([C, W_iter[:, g, :]])
        monthly = ctx["returns"] @ pool.T
        pbo, med = pbo_cscv(monthly, lambda m: ce_lognormal(m, gam), n_chunks=12)
        L.append(f"Overfitting diagnostic (CSCV on {pool.shape[0]} candidates): picking the best "
                 f"by looking **at the history alone** (in-sample CE γ={gam:g}) gives PBO = "
                 f"**{pbo:.2f}**, and the in-sample winner would land, in median, at percentile "
                 f"{med:.0%} out of sample. PBO near 0 means selecting on the history works; "
                 "0.5 or more means it does not. That is why the bot does not select that way.\n")

    L.append("## Caveats\n")
    L.append("- Everything is conditional on the historical window above: no bootstrap creates "
             "crises different from those in the data.")
    L.append("- `shrunk`/`views` only change the means. Volatilities, correlations and tails stay "
             "historical.")
    L.append("- Returns are nominal EUR, net of TER, with free monthly rebalancing "
             "and no tax on rebalancing.")
    L.append(f"\n_Report generated in {time.perf_counter() - t0:.0f}s._")

    tmp = os.path.join(out_dir, "report.md.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    os.replace(tmp, os.path.join(out_dir, "report.md"))
    summary = {
        "status": status, "iterations": len(results), "tickers": tickers,
        "gammas": list(gammas), "bagged": bag.tolist(), "bagged_sd": bag_sd.tolist(),
        "convergence_gap": gap,
    }
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    log.info("[REPORT] written (%s, %d iterations)", status, len(results))


# ═══════════════════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════════════════

def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a = p.add_argument
    a("--name", default="default", help="run name → results/research/<name>/")
    a("--fresh", action="store_true", help="discard an existing run with this name")
    a("--hours", type=float, default=8.0, help="time budget")
    a("--no-early-stop", action="store_true", help="keep going after convergence")
    a("--workers", type=int, default=-1)
    a("--seed", type=int, default=0)
    # problem
    a("--space", default=cfg.SEARCH_CSV)
    a("--drop", nargs="*", default=[], help="tickers to exclude from the universe")
    a("--cap", action="append", default=[], metavar="TICKER=MAX",
      help="override a ticker's upper weight bound from --space, e.g. GOLD=0.15 (repeatable)")
    a("--date-start", default=cfg.DATE_START)
    a("--date-end", default=cfg.DATE_END)
    a("--gammas", type=float, nargs="+", default=[2.0, 3.0, 5.0])
    a("--horizon", type=int, default=cfg.HORIZON_YEARS)
    a("--block", type=int, default=12)
    a("--history-block", type=int, default=24)
    a("--worlds", nargs="+", default=["hist", "shrunk", "views", "regime"])
    a("--view", action="append", default=[], metavar="TICKER=SHARPE",
      help="per-asset Sharpe prior for the 'views' world, e.g. GOLD=0.1 (repeatable)")
    a("--sharpe", type=float, default=0.3, help="neutral Sharpe prior for shrunk/views")
    a("--rf", type=float, default=0.02, help="risk-free rate in the Sharpe prior")
    a("--regime-mix", type=float, default=0.5)
    a("--aggregate", choices=["min", "mean"], default="min")
    a("--dd-limit", type=float, default=None, help="e.g. 0.35 = penalise max_dd_p2 > 35%%")
    # search effort
    a("--n-sim", type=int, default=2000)
    a("--n-sim-final", type=int, default=8000)
    a("--population", type=int, default=1500)
    a("--generations", type=int, default=12)
    # decision
    a("--current", default=None, help="library name of the portfolio you hold now")
    a("--no-library", action="store_true", help="don't include saved portfolios in the report")
    a("--gain-fraction", type=float, default=0.3, help="unrealised gain share of your portfolio")
    a("--tolerance", type=float, default=0.001,
      help="equivalence: mean score within this of the best (0.001 = 0.1 pp/year)")
    a("--val-histories", type=int, default=150)
    a("--val-n-sim", type=int, default=1500)
    # stopping / reporting
    a("--converge-tol", type=float, default=0.005,
      help="stop when every bagged weight's standard error is below this (0.005 = 0.5 pp)")
    a("--min-iters", type=int, default=60)
    a("--report-every", type=float, default=15.0, help="minutes")
    a("--report-only", action="store_true",
      help="rewrite report.md from the stored iterations of --name, without searching")
    return p.parse_args(argv)


def build_context(args) -> tuple[dict, dict]:
    space = load_search_space(args.space)
    drop = {t.upper() for t in args.drop}
    space = sorted([s for s in space if s["ticker"] not in drop], key=lambda s: s["ticker"])
    for c in args.cap:
        t, _, v = c.partition("=")
        match = [s for s in space if s["ticker"] == t.strip().upper()]
        if not match:
            raise SystemExit(f"--cap {c}: {t} is not in the search space")
        match[0]["hi"] = float(v)
    tickers, R = preload_returns([s["ticker"] for s in space],
                                 date_start=args.date_start, date_end=args.date_end)
    # window labels (preload_returns only logs them)
    from engine.data import _load_and_filter, align_on_common_dates
    _, months = align_on_common_dates(
        {t: _load_and_filter(t, True, args.date_start, args.date_end) for t in tickers}, tickers)
    lo = np.array([s["lo"] for s in space])
    hi = np.array([s["hi"] for s in space])
    views = {}
    for v in args.view:
        k, _, val = v.partition("=")
        views[k.strip().upper()] = float(val)

    library, current = {}, None
    if os.path.exists(LIBRARY_FILE):
        with open(LIBRARY_FILE, encoding="utf-8") as f:
            raw = json.load(f)
        for name, pf in raw.items():
            if isinstance(pf, dict) and pf and set(pf) <= set(tickers):
                w = np.array([float(pf.get(t, 0.0)) for t in tickers])
                library[name] = w / w.sum()
    if args.current:
        if args.current not in library:
            raise SystemExit(f"--current {args.current!r} not found in the library, or it holds "
                             f"tickers outside the universe {tickers}")
        current = library[args.current]
    if args.no_library:
        library = {}

    types = load_type_map()
    ter_map = {}
    with open(cfg.TER_FILE, encoding="utf-8") as f:
        next(f)
        for line in f:
            parts = [x.strip() for x in line.split(",")]
            if len(parts) >= 2:
                ter_map[parts[0]] = float(parts[1]) / 100
    spec = EvalSpec(gammas=tuple(args.gammas), n_sim=args.n_sim, horizon_years=args.horizon,
                    block=args.block, dd_limit=args.dd_limit, aggregate=args.aggregate)
    spec.validate()
    search = SearchSpec(population=args.population, generations=args.generations,
                        n_sim_final=args.n_sim_final)
    baselines = baseline_portfolios(R, lo, hi)
    extra = np.array(list(baselines.values()) + ([current] if current is not None else []))

    ctx = dict(
        tickers=tickers, returns=R, space=space, lo=lo, hi=hi, types=types, spec=spec,
        search=search, worlds=args.worlds, sharpe=args.sharpe, rf=args.rf, views=views,
        regime_mix=args.regime_mix, history_block=args.history_block, seed=args.seed,
        extra=extra, baselines=baselines, library=library, current=current,
        current_name=args.current, ter=np.array([ter_map.get(t, 0.0) for t in tickers]),
        window=(f"{months[0][0]}-{months[0][1]:02d}", f"{months[-1][0]}-{months[-1][1]:02d}"),
    )
    # Everything that changes what an iteration computes goes in the hash.
    config = dict(
        tickers=tickers, lo=lo.tolist(), hi=hi.tolist(), window=ctx["window"],
        spec=asdict(spec), search=asdict(search), worlds=args.worlds, sharpe=args.sharpe,
        rf=args.rf, views=views, regime_mix=args.regime_mix, history_block=args.history_block,
        seed=args.seed, extra=extra.round(8).tolist(),
        data=hashlib.sha1(R.tobytes()).hexdigest(),
    )
    return ctx, config


def main(argv=None) -> None:
    args = parse_args(argv)
    out_dir = os.path.join(cfg.RESULTS_DIR, "research", args.name)
    os.makedirs(out_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S",
        handlers=[logging.StreamHandler(), logging.FileHandler(os.path.join(out_dir, "research.log"))],
    )
    for noisy in ("bootstrap.data", "bootstrap.search", "bootstrap.simulation"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    ctx, config = build_context(args)
    config_hash = hashlib.sha1(json.dumps(config, sort_keys=True).encode()).hexdigest()
    store = Store(os.path.join(out_dir, "research.sqlite"), config_hash, config, args.fresh)
    done = store.done_bs()
    n_workers = cpu_count() if args.workers == -1 else max(1, args.workers)
    store.set_args({**vars(args), "workers_resolved": n_workers})
    log.info("[RESEARCH] run=%s  universe=%s  window=%s→%s (%d months)", args.name,
             ctx["tickers"], *ctx["window"], ctx["returns"].shape[0])
    log.info("[RESEARCH] gammas=%s worlds=%s views=%s workers=%d  resumed %d iterations",
             args.gammas, args.worlds, ctx["views"], n_workers, len(done))

    if args.report_only:
        write_report(ctx, args, store, out_dir, "report regenerated")
        return

    deadline = time.time() + args.hours * 3600
    write_status(out_dir, kind="research", name=args.name, pid=os.getpid(), state="running",
                 status="running", started=time.time(), deadline=deadline,
                 iterations=len(done), se=None, converge_tol=args.converge_tol,
                 min_iters=args.min_iters, workers=n_workers)
    next_report = time.time() + args.report_every * 60
    status = "running"
    next_b = 0
    pending = []
    try:
        with Pool(n_workers, initializer=init_worker, initargs=(ctx,)) as pool:
            while True:
                # Keep at most 2 tasks per worker queued (an infinite imap would
                # make the Pool's feeder thread consume the iterator without bound).
                while len(pending) < 2 * n_workers:
                    while next_b in done:
                        next_b += 1
                    pending.append(pool.apply_async(run_iteration, (next_b,)))
                    next_b += 1
                ready = [r for r in pending if r.ready()]
                if not ready:
                    time.sleep(0.2)
                for r in ready:
                    pending.remove(r)
                    res = r.get()
                    store.add(res)
                    done.add(res["b"])
                if ready:
                    results = store.results()
                    gap = bagged_standard_error(results)
                    log.info("[RESEARCH] %d iterations · last %.1fs · score(b=%d)=%s · SE=%s",
                             len(results), res["elapsed"], res["b"],
                             [round(s, 4) for s in res["score"]],
                             f"{gap * 100:.2f}pp" if np.isfinite(gap) else "-")
                    write_status(out_dir, iterations=len(results),
                                 se=float(gap) if np.isfinite(gap) else None)
                    if (not args.no_early_stop and len(results) >= args.min_iters
                            and gap < args.converge_tol):
                        status = "converged"
                        break
                if time.time() > deadline:
                    status = "time budget exhausted"
                    break
                if time.time() > next_report:
                    write_report(ctx, args, store, out_dir, "running")
                    next_report = time.time() + args.report_every * 60
            pool.terminate()
    except KeyboardInterrupt:
        status = "interrupted (Ctrl-C)"
        log.info("[RESEARCH] interrupted — writing final report")
    write_status(out_dir, status=f"{status} · writing the report")
    try:
        write_report(ctx, args, store, out_dir, status)
    finally:
        write_status(out_dir, state="finished", status=status, ended=time.time())
    log.info("[RESEARCH] %s → %s", status, os.path.join(out_dir, "report.md"))


if __name__ == "__main__":
    main()
