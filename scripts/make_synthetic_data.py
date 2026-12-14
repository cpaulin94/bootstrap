#!/usr/bin/env python3
"""Generate a synthetic ``data/standard/`` so the engine, GUI and tests run without market data.

The real series are built from third-party sources (Curvo backtests, MSCI and BarclayHedge
exports, justETF prices) that may not be redistributed, so this public repository ships none
of them. This script writes plausible stand-ins instead: monthly returns from a one-factor
model with Student-t shocks (fat tails), per-asset drift, volatility and market beta chosen by
asset type, and the same date windows and file format as the real ``data/standard/*.csv``.

The numbers are NOT market data. Never draw investment conclusions from them. To work with
real data, see ``data/README.md``.

Usage::

    uv run python scripts/make_synthetic_data.py          # writes data/standard/*.csv
    uv run python scripts/make_synthetic_data.py --seed 7
"""
from __future__ import annotations

import argparse
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import config as cfg

END = (11, 2026)  # last month (month, year) of every synthetic series

# ticker -> first month (month, year) of the series, i.e. the base row with price 10000.
# Windows mirror the real data so that common-window logic behaves the same way.
START = {
    "BTOP50": (11, 1986), "EXUS": (11, 1978), "GOLD": (11, 1978), "GOVH": (12, 1984),
    "HPRD": (11, 1989), "IWMO": (5, 1994), "IWVL": (10, 1997), "LGAP": (11, 1978),
    "MVOL": (4, 1988), "MWEQ": (5, 1994), "PRAM": (11, 1987), "SP5A": (1, 1992),
    "WEBN": (11, 1987), "WRDA": (11, 1978), "XDWS": (11, 1998),
}

# asset TYPE -> (annual drift, annual volatility, beta to the equity factor)
PARAMS = {
    "STOCK": (0.075, 0.15, 1.0),
    "MOMENTUM": (0.080, 0.16, 1.0),
    "VALUE": (0.070, 0.16, 1.0),
    "STOCK_PACIFIC": (0.070, 0.19, 0.9),
    "MIN_VOL": (0.065, 0.11, 0.7),
    "STOCK_EMERGING": (0.075, 0.21, 1.1),
    "CONSUMER_STAPLES": (0.070, 0.12, 0.6),
    "REAL_ESTATE": (0.065, 0.18, 0.9),
    "GOLD": (0.050, 0.16, 0.0),
    "BOND": (0.030, 0.05, -0.1),
    "CTA": (0.050, 0.15, -0.2),
}


def months(start: tuple[int, int], end: tuple[int, int]) -> list[tuple[int, int]]:
    out, (m, y) = [], start
    while (y, m) <= (end[1], end[0]):
        out.append((m, y))
        m, y = (1, y + 1) if m == 12 else (m + 1, y)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--out", default=cfg.STANDARD_DIR)
    args = ap.parse_args()

    from engine.data import load_ter_map, load_type_map
    ters, types = load_ter_map(), load_type_map()

    rng = np.random.default_rng(args.seed)
    calendar = months(min(START.values(), key=lambda t: (t[1], t[0])), END)
    nu = 5.0                                   # Student-t degrees of freedom
    t_scale = np.sqrt((nu - 2) / nu)           # unit-variance t shocks
    market = rng.standard_t(nu, len(calendar)) * t_scale

    os.makedirs(args.out, exist_ok=True)
    for ticker, start in sorted(START.items()):
        mu, vol, beta = PARAMS[types[ticker]]
        m_vol = vol / np.sqrt(12)
        idio_share = max(0.15, 1.0 - min(abs(beta), 1.0) * 0.75)
        eps = rng.standard_t(nu, len(calendar)) * t_scale
        shock = m_vol * (np.sign(beta) * np.sqrt(1 - idio_share) * market * (beta != 0)
                         + np.sqrt(idio_share if beta != 0 else 1.0) * eps)
        log_r = mu / 12 - 0.5 * m_vol ** 2 + shock
        r_all = np.expm1(log_r)
        offset = calendar.index(start)
        ter_m = ters.get(ticker, 0.0) / 100 / 12

        path = os.path.join(args.out, f"{ticker}.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["month_year", "price_eur", "month_return", "month_return_after_TER"])
            price = 10000.0
            w.writerow([f"{start[0]:02d}/{start[1]}", f"{price:.6f}", "", ""])
            for (m, y), r in zip(calendar[offset + 1:], r_all[offset + 1:]):
                price *= 1 + r
                w.writerow([f"{m:02d}/{y}", f"{price:.6f}", f"{r:.8f}", f"{r - ter_m:.8f}"])
        print(f"wrote {path}")
    print("Synthetic data only: do not use these numbers for investment decisions.")


if __name__ == "__main__":
    main()
