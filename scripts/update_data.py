#!/usr/bin/env python3
"""Download the months after the stored raw sources, then run ``preprocess.py``.

The raw files in ``raw_curvo/``, ``raw_msci/``, ``raw_ext/`` and the BTOP50 export are left exactly
as they were downloaded by hand. Everything this script fetches goes to ``data/raw_update/``:

  * ``<TICKER>.csv`` — ``month,price,currency,net_of_ter`` month-end levels from START on. Preprocess
    chains their RETURNS after the series built from the other sources (``_chain_extension``; the
    splice month must be present, so the window always overlaps the existing data) and prints the
    overlap check (correlation, tracking error) for every ticker.
  * ``SOURCES.json`` — what was fetched, from where, when.

and the ECB month-end EUR/USD rates are appended to ``data/fx/EURUSD.csv``.

Sources (public, no account needed):
  * ECB data API, EUR/USD reference rate, series EXR.M.USD.EUR.SP00.E.
  * MSCI's end-of-day index service (the same numbers as the msci.com xlsx exports, checked to the
    last digit for 106800 / 891800 / 892400): USD Net index levels, gross of any fund fee.
  * justETF's price chart of the ETF actually held: EUR market prices, net of the fund's TER
    (grossed up in preprocess, like ``raw_ext/*.csv``). For an accumulating fund the price is the
    total return. BTOP50 is continued with iMGP DBi Managed Futures R EUR itself: BarclayHedge
    blocks automated downloads, and the held fund is what the investor earns (TER 0 in the table:
    its 0.75% is already in the price, nothing is grossed up).

Only complete months are kept (the current month is dropped). Usage::

    uv run python scripts/update_data.py            # fetch + preprocess
    uv run python scripts/update_data.py --no-preprocess
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import config as cfg

START = "2025-01"            # every fetch starts here: well before the oldest stored end (06/2026)
UA = {"User-Agent": "Mozilla/5.0 (bootstrap data updater)"}

# ticker -> (kind, id). kind: "msci" (USD Net index code) or "justetf" (ISIN of the held ETF, EUR)
SOURCES = {
    "XDWS": ("msci", "106800"),        # MSCI World Consumer Staples
    "PRAM": ("msci", "891800"),        # MSCI Emerging Markets
    "WEBN": ("msci", "892400"),        # MSCI ACWI
    "MWEQ": ("justetf", "IE000OEF25S1"),   # Invesco MSCI World Equal Weight (index code not public)
    "IWVL": ("justetf", "IE00BP3QZB59"),   # iShares Edge MSCI World Value Factor
    "IWMO": ("justetf", "IE00BP3QZ825"),   # iShares Edge MSCI World Momentum Factor
    "EXUS": ("justetf", "IE0006WW1TQ4"),   # Xtrackers MSCI World ex USA
    "GOLD": ("justetf", "IE00B4ND3602"),   # iShares Physical Gold ETC
    "GOVH": ("justetf", "LU1708330235"),   # Amundi Core Global Government Bond EUR Hedged
    "HPRD": ("justetf", "IE000G6GSP88"),   # HSBC FTSE EPRA Nareit Developed USD Acc (H4Z7)
    "LGAP": ("justetf", "IE00BFXR5W90"),   # L&G Asia Pacific ex Japan
    "MVOL": ("justetf", "IE00B8FHGS14"),   # iShares MSCI World Min Vol
    "WRDA": ("justetf", "IE00BD4TXV59"),   # UBS Core MSCI World
    "SP5A": ("justetf", "IE00BD4TXW66"),   # UBS Core S&P 500
    "BTOP50": ("justetf", "LU2951555403"),  # iMGP DBi Managed Futures R EUR (held; BTOP50 proxy before)
}


def _get(url: str) -> str:
    """Fetch with the system ``curl``: it uses the operating system's certificate store, which uv's
    standalone Python does not (urllib fails with CERTIFICATE_VERIFY_FAILED on macOS)."""
    r = subprocess.run(["curl", "-sS", "-f", "-L", "-m", "60", "-A", UA["User-Agent"], url],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"download failed ({r.returncode}): {url}\n{r.stderr.strip()}")
    return r.stdout


def last_complete_month(today: dt.date) -> str:
    first = today.replace(day=1)
    prev = first - dt.timedelta(days=1)
    return f"{prev.year:04d}-{prev.month:02d}"


def month_ends(daily: list[tuple[str, float]], last_month: str) -> list[tuple[str, float]]:
    """``[(YYYY-MM-DD, price)]`` (any order) -> the last price of every month up to *last_month*."""
    out: dict[str, tuple[str, float]] = {}
    for d, p in sorted(daily):
        m = d[:7]
        if m <= last_month:
            out[m] = (d, p)
    return [(m, out[m][1]) for m in sorted(out)]


def fetch_justetf(isin: str, last_month: str) -> list[tuple[str, float]]:
    url = (f"https://www.justetf.com/api/etfs/{isin}/performance-chart?locale=it&currency=EUR"
           f"&valuesType=MARKET_VALUE&reduceData=false&includeDividends=false"
           f"&dateFrom={START}-01&dateTo={dt.date.today().isoformat()}")
    series = json.loads(_get(url))["series"]
    return month_ends([(s["date"], float(s["value"]["raw"])) for s in series], last_month)


def fetch_msci(code: str, last_month: str) -> list[tuple[str, float]]:
    end = dt.date.today().strftime("%Y%m%d")
    url = ("https://app2.msci.com/products/service/index/indexmaster/getLevelDataForGraph?"
           f"currency_symbol=USD&index_variant=NETR&start_date={START.replace('-', '')}01&end_date={end}"
           f"&data_frequency=END_OF_MONTH&index_codes={code}")
    levels = json.loads(_get(url))["indexes"]["INDEX_LEVELS"]
    daily = [(f"{x['calc_date'] // 10000:04d}-{x['calc_date'] // 100 % 100:02d}-{x['calc_date'] % 100:02d}",
              float(x["level_eod"])) for x in levels]
    return month_ends(daily, last_month)


def fetch_ecb(last_month: str) -> list[tuple[str, float]]:
    url = ("https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.E?format=csvdata"
           f"&startPeriod={START}&endPeriod={last_month}")
    rows = list(csv.DictReader(_get(url).splitlines()))
    return [(r["TIME_PERIOD"], float(r["OBS_VALUE"])) for r in rows]


def update_fx(ecb: list[tuple[str, float]]) -> int:
    """Append the ECB months missing from EURUSD.csv; months already there must agree."""
    with open(cfg.FX_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    have = {r["month"]: float(r["usd_per_eur"]) for r in rows}
    for m, v in ecb:
        if m in have and abs(have[m] - v) > 1e-4:
            raise ValueError(f"ECB EUR/USD for {m} is {v}, EURUSD.csv has {have[m]}")
    new = [(m, v) for m, v in ecb if m not in have and m > max(have)]
    with open(cfg.FX_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for m, v in new:
            w.writerow([m, f"{v:.4f}", "ECB EXR.M.USD.EUR.SP00.E (end of period)"])
    return len(new)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-preprocess", action="store_true")
    args = ap.parse_args()
    last = last_complete_month(dt.date.today())
    print(f"Last complete month: {last}")
    n = update_fx(fetch_ecb(last))
    print(f"EUR/USD (ECB): +{n} months")
    os.makedirs(cfg.RAW_UPDATE_DIR, exist_ok=True)
    meta = {"fetched_at": dt.datetime.now().isoformat(timespec="seconds"), "start": START,
            "last_month": last, "tickers": {}}
    for t, (kind, ident) in SOURCES.items():
        rows = fetch_msci(ident, last) if kind == "msci" else fetch_justetf(ident, last)
        cur, net = ("USD", 0) if kind == "msci" else ("EUR", 1)
        with open(os.path.join(cfg.RAW_UPDATE_DIR, f"{t}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["month", "price", "currency", "net_of_ter"])
            for m, p in rows:
                w.writerow([m, repr(p), cur, net])
        meta["tickers"][t] = {"kind": kind, "id": ident, "currency": cur, "net_of_ter": bool(net),
                              "first": rows[0][0], "last": rows[-1][0], "months": len(rows)}
        print(f"  {t:7s} {kind:8s} {ident:13s} {rows[0][0]} → {rows[-1][0]}  ({len(rows)} months)")
    with open(os.path.join(cfg.RAW_UPDATE_DIR, "SOURCES.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    if not args.no_preprocess:
        subprocess.run([sys.executable, os.path.join(cfg.BASE_DIR, "scripts", "preprocess.py")], check=True)


if __name__ == "__main__":
    main()
