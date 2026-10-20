#!/usr/bin/env python3
"""
Minimum-risk portfolios per return band, several different ones per band.

For each band of median 10-year annualised return (default 6.0-9.0% in
0.5pp steps) it finds up to --per-band portfolios that minimise risk (worst-2%
max drawdown by default) while staying in the band, each at least
--min-turnover away from the previous ones (see engine/bands.py). Every
proposal is then re-measured at final fidelity (monthly drawdowns, fresh
seed), in the "shrunk" world (neutral expected returns) and on resampled
histories, and compared with your current portfolio.

    uv run scripts/band_search.py --cap GOLD=0.15 --cap BTOP50=0.15 \\
        --current real_love_corr --name bande

Output: results/bands/<name>/report.md and proposals.csv.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import json
import logging
import sys
import time
from multiprocessing import Pool, cpu_count

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import config as cfg
from engine.bands import BandSearchSpec, finalize, level_offset, run_band, turnover
from engine.metrics import effective_n_types
from engine.data import _load_and_filter, align_on_common_dates, load_type_map, preload_returns
from engine.objective import EvalSpec
from engine.runinfo import write_status
from engine.search import load_search_space
from engine.worlds import World, build_worlds, resample_history

log = logging.getLogger("bootstrap.bands")
LIBRARY_FILE = os.path.join(cfg.BASE_DIR, ".portfolio_library.json")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a = p.add_argument
    a("--name", default="default")
    a("--space", default=cfg.SEARCH_CSV)
    a("--cap", action="append", default=[], metavar="TICKER=MAX")
    a("--drop", nargs="*", default=[])
    a("--band-min", type=float, default=0.06)
    a("--band-max", type=float, default=0.09)
    a("--band-step", type=float, default=0.005)
    a("--per-band", type=int, default=6)
    a("--min-turnover", type=float, default=0.30,
      help="minimum share of the portfolio that must differ between proposals of a band")
    a("--risk", choices=["max_dd", "p5"], default="max_dd")
    a("--horizon", type=int, default=cfg.HORIZON_YEARS)
    a("--block", type=int, default=12)
    a("--n-sim", type=int, default=50_000,
      help="paths per portfolio while searching (50k keeps Monte-Carlo noise negligible)")
    a("--n-sim-final", type=int, default=50_000)
    a("--population", type=int, default=1200)
    a("--generations", type=int, default=14)
    a("--resampled", type=int, default=100, help="resampled histories for the robustness check")
    a("--history-block", type=int, default=24)
    a("--current", default=None)
    a("--seed", type=int, default=0)
    a("--workers", type=int, default=-1)
    a("--save-to-library", action="store_true",
      help="also add every proposal to .portfolio_library.json as band_<lo>_<rank>")
    return p.parse_args(argv)


def _fmt(w, tickers, min_w=0.01):
    return ", ".join(f"{tickers[j]} {w[j]:.0%}" for j in np.argsort(-w) if w[j] >= min_w)


def main(argv=None):
    args = parse_args(argv)
    out_dir = os.path.join(cfg.RESULTS_DIR, "bands", args.name)
    os.makedirs(out_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S",
        handlers=[logging.StreamHandler(), logging.FileHandler(os.path.join(out_dir, "band_search.log"))],
    )
    for noisy in ("bootstrap.data", "bootstrap.search", "bootstrap.simulation"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    drop = {t.upper() for t in args.drop}
    space = sorted([s for s in load_search_space(args.space) if s["ticker"] not in drop],
                   key=lambda s: s["ticker"])
    for c in args.cap:
        t, _, v = c.partition("=")
        m = [s for s in space if s["ticker"] == t.strip().upper()]
        if not m:
            raise SystemExit(f"--cap {c}: not in the search space")
        m[0]["hi"] = float(v)
    tickers, R = preload_returns([s["ticker"] for s in space])
    _, months = align_on_common_dates({t: _load_and_filter(t, True, None, None) for t in tickers}, tickers)
    lo = np.array([s["lo"] for s in space])
    hi = np.array([s["hi"] for s in space])

    library = {}
    if os.path.exists(LIBRARY_FILE):
        for name, pf in json.load(open(LIBRARY_FILE, encoding="utf-8")).items():
            if isinstance(pf, dict) and pf and set(pf) <= set(tickers):
                w = np.array([float(pf.get(t, 0.0)) for t in tickers])
                library[name] = w / w.sum()
    current = library.get(args.current) if args.current else None
    if args.current and current is None:
        raise SystemExit(f"--current {args.current!r} not in the library (or outside the universe)")
    feasible_lib = np.array([w for w in library.values()
                             if np.all(w >= lo - 1e-9) and np.all(w <= hi + 1e-9)])

    worlds = {w.name: w for w in build_worlds(R, tickers, args.block, types=load_type_map(),
                                              include=("hist", "shrunk"))}
    spec = EvalSpec(gammas=(3.0,), n_sim=args.n_sim, horizon_years=args.horizon, block=args.block)
    search = BandSearchSpec(population=args.population, generations=args.generations,
                            per_band=args.per_band, min_turnover=args.min_turnover, risk=args.risk)
    edges = np.round(np.arange(args.band_min, args.band_max + 1e-9, args.band_step), 6)
    bands = [(float(a), float(b)) for a, b in zip(edges[:-1], edges[1:])]
    window = [f"{months[0][0]}-{months[0][1]:02d}", f"{months[-1][0]}-{months[-1][1]:02d}"]
    with open(os.path.join(out_dir, "config.json"), "w", encoding="utf-8") as f:
        json.dump({"tickers": tickers, "lo": lo.tolist(), "hi": hi.tolist(), "window": window,
                   "bands": bands, "per_band": args.per_band, "min_turnover": args.min_turnover,
                   "risk": args.risk, "horizon": args.horizon, "block": args.block,
                   "n_sim": args.n_sim, "n_sim_final": args.n_sim_final,
                   "population": args.population, "generations": args.generations,
                   "resampled": args.resampled, "history_block": args.history_block,
                   "current": args.current, "seed": args.seed}, f, indent=1)
    write_status(out_dir, kind="bands", name=args.name, pid=os.getpid(), state="running",
                 status="ricerca nelle fasce", started=time.time(), bands_total=len(bands))
    log.info("[BANDS] universe=%s window=%s→%s (%d months) bands=%s per_band=%d risk=%s caps=%s",
             tickers, months[0], months[-1], len(months), bands, args.per_band, args.risk, args.cap)

    final_spec = EvalSpec(gammas=(3.0,), n_sim=args.n_sim_final, horizon_years=args.horizon,
                          block=args.block)
    screen_seed, final_seed = args.seed + 7, args.seed + 12345
    offset = level_offset(space, worlds["hist"], spec, screen_seed, final_spec, final_seed,
                          np.random.default_rng(args.seed + 3))
    log.info("[BANDS] screening-vs-final level offset: %+.3fpp (bands shifted by it while searching)",
             offset * 100)

    t0 = time.time()
    jobs = [dict(space=space, world=worlds["hist"], spec=spec,
                 band=(b[0] - offset, b[1] - offset), search=search,
                 rng_seed=args.seed * 1000 + i, seed=screen_seed, extra=feasible_lib)
            for i, b in enumerate(bands)]
    n_workers = min(len(jobs), cpu_count() if args.workers == -1 else max(1, args.workers))
    results = [None] * len(jobs)
    try:
        with Pool(n_workers) as pool:
            for i, res in enumerate(pool.imap(run_band, jobs)):
                results[i] = res
                write_status(out_dir, bands_done=i + 1,
                             status=f"fasce completate: {i + 1}/{len(jobs)}")
    except KeyboardInterrupt:
        write_status(out_dir, state="finished", status="interrotto (Ctrl-C)", ended=time.time())
        raise
    # report bands in final units
    for b, res in zip(bands, results):
        for p in res:
            p.band = b
    props = [p for res in results for p in res]
    log.info("[BANDS] %d proposals in %.0fs; final measurements...", len(props), time.time() - t0)
    write_status(out_dir, status="misure finali")

    W = np.array([p.weights for p in props] + ([current] if current is not None else []))
    rng = np.random.default_rng(args.seed + 99)
    resampled = [World(f"h{b}", resample_history(R, rng, args.history_block))
                 for b in range(args.resampled)]
    fm = finalize(W, worlds, final_spec, final_seed, resampled)
    ent = np.array([effective_n_types(w, tickers) for w in W])

    # ── report ────────────────────────────────────────────────────────────
    L = ["# Proposte per fascia di rendimento\n",
         f"_Generato {time.strftime('%Y-%m-%d %H:%M')} · run `{args.name}`_\n",
         "## Impostazioni\n",
         f"- Universo: {', '.join(f'{t}≤{h:.0%}' for t, h in zip(tickers, hi))}",
         f"- Finestra storica: {months[0][0]}-{months[0][1]:02d} → {months[-1][0]}-{months[-1][1]:02d} ({len(months)} mesi)",
         f"- Rendimento = CAGR **mediano** a {args.horizon} anni nella simulazione sulla storia reale "
         f"(block bootstrap {args.block} mesi). Rischio minimizzato: "
         + ("**drawdown massimo nel 2% peggiore**" if args.risk == "max_dd" else "**rendimento del 5% peggiore**"),
         f"- Proposte nella stessa fascia distanti almeno **{args.min_turnover:.0%}** "
         "(quota di portafoglio da spostare per passare dall'una all'altra)\n",
         "## Come leggere le colonne\n",
         f"- **mediano / 5% peggiore / drawdown**: storia reale, {args.n_sim_final:,} simulazioni per "
         "portafoglio con un seed nuovo, drawdown mese per mese. Anche la ricerca usa "
         f"{args.n_sim:,} simulazioni per ogni candidato.",
         "- **tipi eff.**: numero effettivo di classi di asset, cioè l'esponenziale dell'entropia di "
         "Shannon dei pesi sommati per classe (`TYPE` in `TER_table.csv`; le cinque azionarie "
         "globali SP5A/WEBN/MWEQ/EXUS/WRDA contano come una sola classe). Vale 1 con una sola classe "
         "e k con k classi in parti uguali. **Dentro ogni fascia le proposte sono ordinate per "
         "tipi eff. decrescente.** La colonna **#R** è invece la posizione per rischio (1 = il meno "
         "rischioso della fascia).",
         "- **mediano se medie neutre**: stesso portafoglio, ma con tutti gli asset allo stesso Sharpe. "
         "È il rendimento che resta se il vantaggio di alcuni asset nel 1999–2026 non si ripete. "
         "Molto più basso del mediano storico = rendimento dipendente dal periodo.",
         f"- **storie alternative**: mediana e intervallo 10–90% su {args.resampled} storie ricampionate. "
         "Dice quanto sono solidi i numeri.",
         "- **da attuale**: quota di portafoglio da spostare rispetto al portafoglio attuale.\n"]

    def row(i, label):
        rp = fm.resampled_p50[:, i]
        rd = fm.resampled_dd[:, i]
        tv = f"{turnover(current, W[i:i + 1])[0]:.0%}" if current is not None else "–"
        shr = f"{fm.shrunk_p50[i]:.1%}" if fm.shrunk_p50 is not None else "–"
        return (f"| {label} | **{ent[i]:.2f}** | {_fmt(W[i], tickers)} | **{fm.ret_p50[i]:.2%}** | {fm.ret_p5[i]:+.1%} | "
                f"**{fm.max_dd[i]:.0%}** | {shr} | {np.median(rp):.1%} [{np.percentile(rp, 10):.1%}–"
                f"{np.percentile(rp, 90):.1%}] | {np.median(rd):.0%} | {tv} |")

    hdr = ("| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | "
           "storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |")
    sep = "|---|---|---|---|---|---|---|---|---|---|"
    ic = len(props)
    if current is not None:
        L += [f"## Portafoglio attuale: {args.current}\n", hdr, sep, row(ic, "attuale"), ""]
    for band in bands:
        idx = [i for i, p in enumerate(props) if p.band == band]
        L.append(f"## Fascia {band[0]:.1%} – {band[1]:.1%}\n")
        if not idx:
            L.append("_Nessun portafoglio trovato in questa fascia con i vincoli dati._\n")
            continue
        L += [hdr, sep]
        for i in sorted(idx, key=lambda i: -ent[i]):
            flag = "" if band[0] - 0.0015 <= fm.ret_p50[i] < band[1] + 0.0015 else " ⚠"
            L.append(row(i, f"{props[i].rank}{flag}"))
        if len(idx) > 1:
            d = [turnover(W[a], W[b:b + 1])[0] for n, a in enumerate(idx) for b in idx[n + 1:]]
            L.append(f"\n_Distanza minima tra le proposte: {min(d):.0%}. "
                     f"Proposte trovate: {len(idx)} di {args.per_band} "
                     "(se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con "
                     "budget crescente)._")
        if current is not None:
            better = [props[i].rank for i in idx if fm.max_dd[i] < fm.max_dd[ic]]
            L.append(f"_Con drawdown inferiore all'attuale ({fm.max_dd[ic]:.0%}): "
                     + (", ".join(f"#{r}" for r in better) if better else "nessuna") + "._\n")
        else:
            L.append("")
    L += ["## Avvertenze\n",
          "- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.",
          "- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): "
          "confrontalo sempre con la colonna delle medie neutre.",
          "- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse."]
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(out_dir, "proposals.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["band_lo", "band_hi", "rank"] + tickers +
                   ["eff_n_types", "ret_p50", "ret_p5", "max_dd_p2_monthly", "shrunk_p50"])
        for i, p in enumerate(props):
            w.writerow([p.band[0], p.band[1], p.rank] + [round(x, 4) for x in W[i]] +
                       [round(ent[i], 3), round(fm.ret_p50[i], 5), round(fm.ret_p5[i], 5), round(fm.max_dd[i], 5),
                        round(fm.shrunk_p50[i], 5) if fm.shrunk_p50 is not None else ""])
    if args.save_to_library:
        lib = json.load(open(LIBRARY_FILE, encoding="utf-8"))
        for i, p in enumerate(props):
            lib[f"band_{p.band[0] * 100:.1f}_{p.rank}"] = {
                t: round(float(x), 4) for t, x in zip(tickers, W[i]) if x >= 0.0005}
        tmp = LIBRARY_FILE + ".tmp"
        json.dump(lib, open(tmp, "w", encoding="utf-8"), indent=2)
        os.replace(tmp, LIBRARY_FILE)
    write_status(out_dir, state="finished", status="completata", ended=time.time())
    log.info("[BANDS] done in %.0fs → %s", time.time() - t0, os.path.join(out_dir, "report.md"))


if __name__ == "__main__":
    main()
