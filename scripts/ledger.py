#!/usr/bin/env python3
"""
The results ledger from the command line (results/ledger.json).

    uv run scripts/ledger.py harvest            # register every finished run + library
    uv run scripts/ledger.py verify             # measure what is not verified yet
    uv run scripts/ledger.py top --gamma 3      # leaderboard in the terminal
    uv run scripts/ledger.py serve --open       # research dashboard without the GUI

See engine/ledger.py for what "verified" means and why every verified
portfolio is comparable with every other.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import logging
import sys
import time
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import config as cfg
from engine import ledger as L
from bootstrap_gui.library import PortfolioLibrary
from bootstrap_gui.research_server import ResearchServer
from bootstrap_gui.research_service import ResearchService


def _service() -> ResearchService:
    lib = PortfolioLibrary(cfg.BASE_DIR)
    return ResearchService(library_get=lambda: dict(lib.portfolios),
                           library_add=lambda name, w: lib.add(name, w))


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("harvest", help="register every finished run, the library and the baselines")
    sub.add_parser("verify", help="harvest, then measure every pending portfolio")
    t = sub.add_parser("top", help="leaderboard on the mean robust score")
    t.add_argument("--gamma", type=float, default=3.0)
    t.add_argument("-n", type=int, default=15)
    s = sub.add_parser("serve", help="research dashboard on localhost")
    s.add_argument("--port", type=int, default=0)
    s.add_argument("--open", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    for noisy in ("bootstrap.data", "bootstrap.search", "bootstrap.simulation", "bootstrap.worlds"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    svc = _service()
    if args.cmd in ("harvest", "verify", "serve"):
        print("nuovi portafogli:", svc.harvest())
    if args.cmd == "verify":
        t0 = time.time()
        n = svc.verify()
        print(f"verificati {n} portafogli in {time.time() - t0:.0f}s")
    elif args.cmd == "top":
        ctx = svc.ctx()
        out = L.board(svc.ledger, ctx.key, ctx.tickers,
                      objectives=[(f"rs_mean_{L.gamma_tag(args.gamma)}", "max"), ("max_dd", "min")],
                      equiv_gamma=args.gamma, current_weights=svc.current_weights())
        print(f"{'#':>3}  {'score medio':>11}  {'mediano':>8}  {'drawdown':>8}  flag  portafoglio")
        for r in out["rows"][:args.n]:
            m = r["metrics"]
            flag = ("F" if r["frontier"] else " ") + ("=" if r["equivalent"] else " ") + \
                   ("★" if r["recommended"] else " ") + ("A" if r["current"] else " ")
            print(f"{r['rank']:>3}  {m[out['equiv_metric']] * 100:>10.2f}%  {m['ret_p50'] * 100:>7.2f}%  "
                  f"{m['max_dd'] * 100:>7.1f}%  {flag}  {r['label']}")
        print("F = frontiera (score medio vs drawdown) · = equivalente al migliore · ★ consigliato · A attuale")
    elif args.cmd == "serve":
        srv = ResearchServer(svc, port=args.port)
        url = srv.start()
        print("dashboard:", url, "(Ctrl-C per uscire)")
        svc.start_verify_thread()
        if args.open:
            webbrowser.open(url)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            srv.stop()


if __name__ == "__main__":
    main()
