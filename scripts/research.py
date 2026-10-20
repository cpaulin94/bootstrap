#!/usr/bin/env python3
"""
Robust portfolio research bot — runs for hours, converges to ONE answer.

What it does (PLAN_RESEARCH_BOT.md, Parts 3-4):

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
        --current real_love_corr --name overnight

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
    return next(i for i, n in enumerate(names) if n.startswith(f"ATTUALE {current}"))


def _pct(x: float) -> str:
    return f"{x * 100:+.2f}%" if np.isfinite(x) else "n/d"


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
        cands[f"bagged γ={gam:g} (arrotondato)"] = round_portfolio(bag[g], lo, hi)
        if point is not None:
            cands[f"ottimo puntuale γ={gam:g} (storia reale)"] = point[g]
    for k, v in ctx["baselines"].items():
        cands[f"baseline {k}"] = v
    if ctx["current_name"]:
        cands[f"ATTUALE {ctx['current_name']}"] = ctx["current"]
    for k, v in ctx["library"].items():
        cands.setdefault(f"libreria: {k}", v)
    C = np.array(list(cands.values()))
    # Library / current portfolios may break this run's bounds (e.g. --cap):
    # they stay in the tables for comparison but can never be recommended.
    feasible = np.all((C >= lo - 1e-9) & (C <= hi + 1e-9), axis=1)
    names = [n if ok else f"{n} ⚠ fuori vincoli" for n, ok in zip(cands, feasible)]

    # ── scores on the real history (final fidelity, fresh seed) ────────────
    rep_seed = ctx["seed"] + 999_331
    spec_final = EvalSpec(**{**asdict(spec), "n_sim": ctx["search"].n_sim_final})
    ev = evaluate(C, real_worlds, spec_final, rep_seed)
    headline = [i for i, n in enumerate(names) if not n.startswith("libreria")]
    ev_m = evaluate(C[headline], real_worlds, spec_final, rep_seed, monthly=True)

    # ── parameter uncertainty: resampled histories ─────────────────────────
    spec_val = EvalSpec(**{**asdict(spec), "n_sim": args.val_n_sim})
    S = resampled_scores(C, ctx["returns"], build, spec_val, args.val_histories,
                         seed=ctx["seed"] + 424_242, history_block=args.history_block)

    ter = ctx["ter"]
    cur = ctx["current"]
    S_rec = np.where(feasible[None, None, :], S, -np.inf)   # choice restricted to feasible
    L = []
    L.append("# Report ricerca portafoglio robusta\n")
    L.append(f"_Stato: **{status}** · aggiornato {time.strftime('%Y-%m-%d %H:%M')} · "
             f"{len(results)} iterazioni · run `{args.name}`_\n")
    L.append("## Impostazioni\n")
    L.append(f"- Universo ({len(tickers)}): {', '.join(tickers)}")
    L.append(f"- Finestra storica comune: **{ctx['window'][0]} → {ctx['window'][1]}** "
             f"({ctx['returns'].shape[0]} mesi)")
    L.append(f"- Orizzonte {spec.horizon_years} anni, blocchi {spec.block} mesi, "
             f"storie ricampionate a blocchi di {args.history_block} mesi")
    L.append(f"- γ (avversione al rischio): {', '.join(f'{g:g}' for g in gammas)} · "
             f"aggregazione tra mondi: **{spec.aggregate}**"
             + (f" · limite drawdown p{spec.dd_pct:g}: {spec.dd_limit:.0%}" if spec.dd_limit else ""))
    L.append("- Mondi:")
    for w in real_worlds:
        extra = ""
        if "regime_block_counts" in w.info:
            extra = " — blocchi per regime: " + "; ".join(
                f"{k}: {v}" for k, v in w.info["regime_block_counts"].items())
        L.append(f"  - `{w.name}`: {w.description}{extra}")
    gap = bagged_standard_error(results)
    L.append("- Convergenza: errore standard max dei pesi bagged = "
             + (f"**±{gap * 100:.2f} pp**" if np.isfinite(gap) else "n/d")
             + f" (soglia {args.converge_tol * 100:.1f} pp)")
    L.append(f"- Equivalenti: score medio entro **{args.tolerance * 100:.2f} pp/anno** dal migliore, "
             f"su {args.val_histories} storie ricampionate\n")

    L.append("## Come leggerlo\n")
    L.append("- **CE (equivalente certo)**: il rendimento annuo *garantito* che considereresti "
             "equivalente alla distribuzione rischiosa. Più γ è alto, più contano gli scenari brutti.")
    L.append("- **score** = CE nel mondo peggiore. Lo si massimizza.")
    L.append("- **score medio**: lo score medio su molte storie alternative plausibili (incertezza sui "
             "parametri). È su questo che si sceglie. Gli **equivalenti** sono i portafogli entro la "
             "tolleranza dal migliore: la differenza è troppo piccola per contare, quindi si prende il "
             "più semplice (meno asset, TER più basso, meno turnover rispetto al portafoglio attuale).")
    L.append("- **P(≥ migliore)**: in quante storie alternative il portafoglio batte il migliore. "
             "Serve solo come indicazione: un portafoglio molto volatile può vincere a volte "
             "ma perdere in media.")
    L.append("- **Portafoglio bagged**: media degli ottimi trovati su tutte le storie ricampionate. "
             "Tende a essere stabile e diversificato, al contrario dell'ottimo puntuale, "
             "che finisce sugli spigoli.\n")

    # ── "which gamma are you?" — outcomes of each gamma's recommendation ──
    recs = []
    for g in range(len(gammas)):
        _, _, mask_g = equivalence_set(S_rec[:, g, :], tolerance=args.tolerance)
        recs.append(min(np.flatnonzero(mask_g), key=lambda i: simplicity_key(C[i], ter, cur)))
    L.append("## Scegli il tuo γ\n")
    L.append("Ogni γ ha il suo portafoglio raccomandato. Scegli la riga i cui scenari "
             "(nella storia reale, 10 anni, EUR nominali) ti farebbero dormire tranquillo:\n")
    L.append("| γ | raccomandato | rend. annuo mediano | 5% peggiore (rend. annuo) | "
             "drawdown max nel 2% peggiore |")
    L.append("|---|---|---|---|---|")
    rows = [(f"{gam:g}", recs[g]) for g, gam in enumerate(gammas)]
    if ctx["current_name"]:
        rows.append(("(attuale)", _current_index(names, ctx["current_name"])))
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
        L.append(f"**Raccomandato (il più semplice tra gli equivalenti): {names[rec]}**  \n"
                 f"{_fmt_w(C[rec], tickers)}\n")
        L.append("Pesi bagged ± dispersione tra iterazioni: "
                 + ", ".join(f"{tickers[j]} {bag[g, j]:.1%}±{bag_sd[g, j]:.1%}"
                             for j in np.argsort(-bag[g]) if bag[g, j] >= 0.005) + "\n")

        order = sorted(range(len(names)), key=lambda i: -Sg[:, i].mean())
        show = [i for i in order if i in headline or mask[i]][:25]
        wn = ev.world_names
        L.append("| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | "
                 + " | ".join(f"CE {w}" for w in wn) + " | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |")
        L.append("|" + "---|" * (7 + len(wn)))
        for i in show:
            dd = ev_m.max_dd[0, headline.index(i)] if i in headline else ev.max_dd[0, i]
            L.append(
                f"| {'**' if i == rec else ''}{names[i]}{'**' if i == rec else ''} | "
                f"{_pct(Sg[:, i].mean())} | {p[i]:.0%} | {_pct(ev.score[g, i])} | "
                + " | ".join(_pct(ev.ce[k, g, i]) for k in range(len(wn)))
                + f" | {_pct(ev.ret_p5[0, i])} | {dd:.1%}{'' if i in headline else '*'} | "
                f"{int((C[i] >= 0.02).sum())} |")
        L.append(f"\n_{int(mask.sum())} portafogli equivalenti su {len(names)} candidati. "
                 "* = drawdown misurato a fine blocco (sottostima).\n_")

        if ctx["current_name"]:
            ic = _current_index(names, ctx["current_name"])
            gain = float(np.mean(Sg[:, rec] - Sg[:, ic]))
            turn, tax = switch_cost(cur, C[rec], args.gain_fraction)
            L.append(f"**Cambio da {ctx['current_name']}**: vantaggio medio {_pct(gain)} l'anno "
                     f"(P che l'attuale sia almeno pari: {p[ic]:.0%}"
                     f"{', già tra gli equivalenti' if mask[ic] else ''}). "
                     f"Turnover {turn:.0%}; tasse vendendo tutto subito ≈ {tax:.2%} del patrimonio "
                     f"(con plusvalenze latenti al {args.gain_fraction:.0%}) → recuperate in "
                     f"{breakeven_years(gain, tax):.1f} anni. Se ci arrivi coi nuovi versamenti "
                     "il costo fiscale è zero.\n")

        # CSCV on the candidate pool + every iteration's optimum
        pool = np.vstack([C, W_iter[:, g, :]])
        monthly = ctx["returns"] @ pool.T
        pbo, med = pbo_cscv(monthly, lambda m: ce_lognormal(m, gam), n_chunks=12)
        L.append(f"Diagnostica overfitting (CSCV su {pool.shape[0]} candidati): se si scegliesse "
                 f"il migliore guardando **solo la storia** (CE γ={gam:g} in-sample), PBO = "
                 f"**{pbo:.2f}** e il vincitore in-sample finirebbe in mediana al percentile "
                 f"{med:.0%} out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia "
                 "funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.\n")

    L.append("## Avvertenze\n")
    L.append("- Tutto è condizionato alla finestra storica sopra: nessun bootstrap crea crisi "
             "diverse da quelle presenti nei dati.")
    L.append("- `shrunk`/`views` cambiano solo le medie. Volatilità, correlazioni e code restano "
             "quelle storiche.")
    L.append("- I rendimenti sono nominali in EUR, al netto del TER, con ribilanciamento mensile "
             "gratuito e senza tasse sui ribilanciamenti.")
    L.append(f"\n_Report generato in {time.perf_counter() - t0:.0f}s._")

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
        write_report(ctx, args, store, out_dir, "report rigenerato")
        return

    deadline = time.time() + args.hours * 3600
    write_status(out_dir, kind="research", name=args.name, pid=os.getpid(), state="running",
                 status="in corso", started=time.time(), deadline=deadline,
                 iterations=len(done), se=None, converge_tol=args.converge_tol,
                 min_iters=args.min_iters, workers=n_workers)
    next_report = time.time() + args.report_every * 60
    status = "in corso"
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
                        status = "convergito"
                        break
                if time.time() > deadline:
                    status = "tempo esaurito"
                    break
                if time.time() > next_report:
                    write_report(ctx, args, store, out_dir, "in corso")
                    next_report = time.time() + args.report_every * 60
            pool.terminate()
    except KeyboardInterrupt:
        status = "interrotto (Ctrl-C)"
        log.info("[RESEARCH] interrupted — writing final report")
    write_status(out_dir, status=f"{status} · scrivo il report")
    try:
        write_report(ctx, args, store, out_dir, status)
    finally:
        write_status(out_dir, state="finished", status=status, ended=time.time())
    log.info("[RESEARCH] %s → %s", status, os.path.join(out_dir, "report.md"))


if __name__ == "__main__":
    main()
