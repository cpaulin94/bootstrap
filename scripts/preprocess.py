#!/usr/bin/env python3
"""
Preprocess raw ETF price CSVs into standardised monthly-return CSVs.

Supported sources
-----------------
  raw_curvo/  – Curvo exports
                Header: ``Data,<name>``
                Separator: comma
                Date format: ``MM/YYYY``
                Decimal: period  (e.g. ``10067.64``)

  raw_msci/   – MSCI / direct index exports, either
                * ``<TICKER>.xlsx`` — the file msci.com's end-of-day index
                  tool downloads, unmodified (parsed with the stdlib, see
                  :func:`_parse_msci_xlsx`; its "Currency:" header cell is
                  cross-checked against TER_table.csv), or
                * ``<TICKER>.csv`` — ``Date;TICKER;;;`` header, semicolon
                  separator, ``YYYY-MM-DD`` dates, comma decimals.

  BTOP50      – ``data/BTOP50_Index_historical_data 3.csv``, a two-table
                export (monthly % returns, then a VAMI price-index table).
                We parse the VAMI table (semicolon-separated, comma decimal,
                ``Year;Jan;Feb;...;Dec`` grid) directly as a price series —
                see :func:`_parse_btop50_vami`.

  raw_update/ – automatic monthly updates from ``scripts/update_data.py``
                (``month,price,currency,net_of_ter``), chained LAST, after
                any raw_ext extension; see :func:`_load_update`.

  raw_ext/    – data used to EXTEND a series past the end of its main
                source (see :func:`_load_extension` / :func:`_chain_extension`):
                ``<TICKER>.xlsx`` = msci.com index export (gross, any currency)
                or ``<TICKER>.csv`` = ``month,price_eur`` EUR prices of an
                accumulating ETF (net of its TER, grossed up here).

All sources are normalised to the same output schema:
  month_year, price_eur, month_return, month_return_after_TER
where ``month_year`` is stored as ``MM/YYYY``.

Currency: every output series is in EUR — the currency the investor
actually holds the (unhedged) ETF in. ``TER_table.csv``'s ``CURRENCY``
column records each RAW source's currency; USD sources are converted with
month-end EUR/USD from ``data/fx/EURUSD.csv`` (ECB reference rates, see
``data/README.md``), i.e. ``price_eur = price_usd / usd_per_eur``, which is
exactly ``(1 + r_usd)(1 + r_fx) - 1`` month by month. Months without an FX
rate (before 12/1998) are dropped rather than left in USD. Mixing a USD
series into a EUR matrix used to give XDWS and BTOP50 the wrong crisis
behaviour and the wrong correlations (the dollar rallies in crises).

A row's ``month_return`` is the return REALISED DURING that calendar month
— i.e. ``price[month] / price[previous month] - 1`` — so the FIRST row of
each series has an empty return (there is no prior price) and every
subsequent row's return is attributed to the month it actually happened in.
(An earlier version of this script attributed month M's return to row M-1,
which shifted every historical crash back by one month — e.g. October 1987
and March 2020 losses were mislabelled September 1987 / February 2020 — and
silently broke any ``date_start``/``date_end`` filter by one month.)

Usage:  python scripts/preprocess.py
"""

from __future__ import annotations

import csv
import os
import re
import sys
import zipfile

# ensure repo root is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import config as cfg


# ── parsers ───────────────────────────────────────────────────────────────────

def _parse_curvo(raw_path: str) -> list[tuple[str, float]]:
    """Parse a Curvo CSV → list of (``MM/YYYY``, price)."""
    rows: list[tuple[str, float]] = []
    with open(raw_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)  # skip header  ("Data,<ETF name>")
        for line in reader:
            if len(line) < 2:
                continue
            date_str = line[0].strip()          # already MM/YYYY
            try:
                price = float(line[1].strip())
            except ValueError:
                continue
            rows.append((date_str, price))
    return rows


def _parse_msci(raw_path: str) -> list[tuple[str, float]]:
    """Parse an MSCI/direct-export CSV → list of (``MM/YYYY``, price).

    Handles:
    * Semicolon delimiter
    * European decimal separator (comma → period)
    * Date format ``YYYY-MM-DD`` → converted to ``MM/YYYY``
    """
    rows: list[tuple[str, float]] = []
    with open(raw_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter=";")
        next(reader)  # skip header  ("Date;TICKER;;;")
        for line in reader:
            if len(line) < 2:
                continue
            date_raw  = line[0].strip()                     # YYYY-MM-DD
            price_raw = line[1].strip().replace(",", ".")   # European decimal
            if not date_raw or not price_raw:
                continue
            try:
                price = float(price_raw)
            except ValueError:
                continue
            # YYYY-MM-DD  →  MM/YYYY
            parts = date_raw.split("-")
            date_str = f"{parts[1]}/{parts[0]}"
            rows.append((date_str, price))
    return rows


_XLSX_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _parse_msci_xlsx(raw_path: str) -> tuple[list[tuple[str, float]], str | None]:
    """Parse msci.com's end-of-day index ``.xlsx`` → ``(rows, currency)``.

    Stdlib only (``zipfile`` + ``xml.etree``) so the repo needs no Excel
    dependency. Layout: a few header rows (``Index Level:``, ``Currency:``,
    ...), then ``Date | <index name>`` and one ``YYYY-MM-DD | level`` row per
    month-end in columns A/B. Column E holds a disclaimer, ignored.

    Returns ``(MM/YYYY, level)`` rows and the currency found next to the
    ``Currency:`` label (``None`` if the file has none).
    """
    import xml.etree.ElementTree as ET

    with zipfile.ZipFile(raw_path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{_XLSX_NS}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{_XLSX_NS}t")))
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))

    def cell_value(c):
        v = c.find(f"{_XLSX_NS}v")
        if v is None:
            return None
        return shared[int(v.text)] if c.get("t") == "s" else v.text

    rows: list[tuple[str, float]] = []
    currency = None
    for row in sheet.iter(f"{_XLSX_NS}row"):
        cells = {re.sub(r"\d", "", c.get("r")): cell_value(c) for c in row.iter(f"{_XLSX_NS}c")}
        a, b = (cells.get("A") or "").strip(), cells.get("B")
        if a == "Currency:" and b:
            currency = b.strip().upper()
        elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", a) and b is not None:
            rows.append((f"{a[5:7]}/{a[0:4]}", float(b)))
    return rows, currency


def _load_fx(path: str) -> dict[str, float]:
    """``data/fx/EURUSD.csv`` → ``{"MM/YYYY": usd_per_eur}`` (month-end)."""
    fx: dict[str, float] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            y, m = r["month"].split("-")
            fx[f"{m}/{y}"] = float(r["usd_per_eur"])
    return fx


def _to_eur(
    rows: list[tuple[str, float]],
    currency: str,
    fx: dict[str, float],
) -> list[tuple[str, float]]:
    """Convert a ``(MM/YYYY, price)`` series to EUR — see the module docstring.

    EUR rows pass through untouched. USD rows become ``price / usd_per_eur``;
    months with no FX rate are dropped, and the result must still be
    contiguous (a gap would silently become one multi-month "monthly" return).
    """
    if currency == "EUR":
        return rows
    if currency != "USD":
        raise ValueError(f"Unsupported source currency {currency!r} (only EUR, USD)")
    out = [(d, p / fx[d]) for d, p in rows if d in fx]
    dropped = len(rows) - len(out)
    if dropped:
        print(f"  [FX] dropped {dropped} rows with no EUR/USD rate "
              f"(kept {out[0][0] if out else '-'} → {out[-1][0] if out else '-'})")
    for (d0, _), (d1, _) in zip(out, out[1:]):
        m0, y0 = map(int, d0.split("/"))
        m1, y1 = map(int, d1.split("/"))
        if (y1 * 12 + m1) - (y0 * 12 + m0) != 1:
            raise ValueError(f"FX conversion left a gap between {d0} and {d1}")
    return out


# Tickers whose extension source is the instrument actually held and is
# PREFERRED wherever it exists: the main source is cut at the extension's
# first month instead of its own last month. GOVH: the Curvo series is the
# FTSE WGBI (EUR hedged) index, which matched the held ETF (Amundi Core Global
# Government Bond EUR Hedged, LU1708330235, JPM GBI Global hedged) with
# correlation 0.995 in 2018-19, but only 0.64-0.83 from 2020 on (tracking
# error 2-4%/yr). Everywhere else the extension only appends after the main
# source ends.
PREFER_EXTENSION = {"GOVH"}


def _chain_extension(
    rows: list[tuple[str, float]],
    ext: list[tuple[str, float]],
    gross_up_ter_pct: float,
    source: str,
) -> list[tuple[str, float]]:
    """Append the months of *ext* that come after the end of *rows*,
    chaining *ext*'s RETURNS onto *rows*' last level.

    Both series must already be in EUR. Only returns are used, so the two
    sources never have to agree on a price level. The extension's price for
    the last month of *rows* must exist, since that is the splice point.
    *gross_up_ter_pct* > 0 when *ext* is an ETF price series (already net of
    that TER): every raw source here is treated as gross and
    ``_write_standard`` deducts TER afterwards, so without the gross-up the
    extended months would pay the TER twice.
    """
    prices = dict(ext)

    def key(d):
        m, y = map(int, d.split("/"))
        return y * 12 + m

    last_date, last_price = rows[-1]
    if last_date not in prices:
        raise ValueError(f"{source} has no price for {last_date}, the last month "
                         f"of the base series, so it cannot be chained")
    later = sorted((d for d in prices if key(d) > key(last_date)), key=key)
    monthly_ter = (1.0 + gross_up_ter_pct / 100.0) ** (1.0 / 12.0)
    out = list(rows)
    prev_d, level = last_date, last_price
    for d in later:
        if key(d) - key(prev_d) != 1:
            raise ValueError(f"{source}: gap between {prev_d} and {d}")
        level *= prices[d] / prices[prev_d] * monthly_ter
        out.append((d, level))
        prev_d = d
    print(f"  [EXT] {source}: +{len(later)} months "
          f"({later[0] if later else '-'} → {later[-1] if later else '-'})"
          + (f", TER {gross_up_ter_pct}% grossed up" if gross_up_ter_pct else ""))
    return out


def _load_extension(
    ticker: str,
    ter_pct: float,
    fx: dict[str, float],
) -> tuple[list[tuple[str, float]], float, str] | None:
    """Find ``raw_ext/<TICKER>.xlsx`` or ``raw_ext/<TICKER>.csv``.

    * ``.xlsx``: an msci.com index export. The index is gross of any fund TER
      (no gross-up needed); its currency comes from the file, and it is
      converted to EUR here.
    * ``.csv``: ``month,price_eur`` month-end EUR prices of an accumulating ETF
      (or a Curvo backtest of one), i.e. already NET of the fund's TER, so it
      is grossed up by *ter_pct*.

    Returns ``(eur_rows, gross_up_ter_pct, source_name)``, or ``None``.
    """
    base = os.path.join(cfg.RAW_EXT_DIR, ticker)
    if os.path.exists(base + ".xlsx"):
        rows, cur = _parse_msci_xlsx(base + ".xlsx")
        if cur is None:
            raise ValueError(f"{base}.xlsx has no Currency: cell")
        return _to_eur(rows, cur, fx), 0.0, f"{ticker}.xlsx ({cur} index)"
    if os.path.exists(base + ".csv"):
        rows = []
        with open(base + ".csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                y, m = r["month"].split("-")
                rows.append((f"{m}/{y}", float(r["price_eur"])))
        return rows, ter_pct, f"{ticker}.csv (EUR ETF prices)"
    return None


def _load_update(
    ticker: str,
    ter_pct: float,
    fx: dict[str, float],
) -> tuple[list[tuple[str, float]], float, str] | None:
    """``raw_update/<TICKER>.csv`` (written by ``scripts/update_data.py``): ``month,price,currency,
    net_of_ter`` month-end levels, chained after everything else. Converted to EUR here; grossed up
    by *ter_pct* when ``net_of_ter`` is 1 (an ETF price), not when it is an index level.
    """
    path = os.path.join(cfg.RAW_UPDATE_DIR, ticker + ".csv")
    if not os.path.exists(path):
        return None
    with open(path, newline="", encoding="utf-8") as f:
        recs = list(csv.DictReader(f))
    if not recs:
        return None
    cur = {r["currency"].strip().upper() for r in recs}
    if len(cur) != 1:
        raise ValueError(f"{path}: mixed currencies {cur}")
    cur = cur.pop()
    rows = [(f"{r['month'][5:7]}/{r['month'][0:4]}", float(r["price"])) for r in recs]
    net = recs[0]["net_of_ter"].strip() == "1"
    return _to_eur(rows, cur, fx), (ter_pct if net else 0.0), f"raw_update/{ticker}.csv ({cur})"


def _overlap_check(base: list[tuple[str, float]], upd: list[tuple[str, float]], source: str) -> None:
    """Print how closely the update's monthly returns follow the base series where both exist."""
    b, u = dict(base), dict(upd)

    def prev(d):
        m, y = map(int, d.split("/"))
        return f"{12 if m == 1 else m - 1:02d}/{y - 1 if m == 1 else y:04d}"

    pairs = [(b[d] / b[prev(d)] - 1, u[d] / u[prev(d)] - 1)
             for d in b if d in u and prev(d) in b and prev(d) in u]
    if len(pairs) < 3:
        print(f"  [CHECK] {source}: only {len(pairs)} overlapping months")
        return
    import statistics as st
    x, y = zip(*pairs)
    diff = [a - c for a, c in pairs]
    corr = st.correlation(x, y)
    te = st.stdev(diff) * 12 ** 0.5
    print(f"  [CHECK] {source}: {len(pairs)} overlapping months, corr {corr:.4f}, "
          f"tracking error {te:.2%}/yr, mean gap {st.mean(diff) * 12:+.2%}/yr")


def _parse_btop50_vami(raw_path: str) -> list[tuple[str, float]]:
    """Parse the VAMI (price-index) table out of the BTOP50 export → list of
    (``MM/YYYY``, price), chronological, with a synthetic base row one month
    before the first real entry (price=1000, matching the source's own
    normalisation) so the very first real month gets a return like every
    other series.

    The file contains TWO tables (see module docstring): a monthly-%-return
    grid first, then a blank/label row, then the VAMI price grid we use here
    — ``;Jan;Feb;...;Dec`` header, ``Year;v1;v2;...;v12`` data rows,
    semicolon-separated, comma decimals, trailing months of the final
    (incomplete) year left blank.
    """
    with open(raw_path, newline="", encoding="utf-8") as f:
        raw_lines = list(csv.reader(f, delimiter=";"))

    vami_start = None
    for i, line in enumerate(raw_lines):
        if any("VAMI" in cell for cell in line):
            vami_start = i + 2   # skip the label row and the "Jan;Feb;..." header row
            break
    if vami_start is None:
        raise ValueError(f"No VAMI table found in {raw_path}")

    entries: list[tuple[int, int, float]] = []   # (year, month, price)
    for line in raw_lines[vami_start:]:
        if not line or not line[0].strip():
            continue
        year = int(line[0].strip())
        for m, cell in enumerate(line[1:13], start=1):
            cell = cell.strip().replace(",", ".")
            if not cell:
                continue
            entries.append((year, m, float(cell)))

    entries.sort(key=lambda e: (e[0], e[1]))
    if not entries:
        raise ValueError(f"VAMI table in {raw_path} had no data rows")

    first_year, first_month, _ = entries[0]
    base_year, base_month = (first_year - 1, 12) if first_month == 1 else (first_year, first_month - 1)

    rows = [(f"{base_month:02d}/{base_year:04d}", 1000.0)]
    rows += [(f"{m:02d}/{y:04d}", price) for y, m, price in entries]
    return rows


# ── shared writer ─────────────────────────────────────────────────────────────

def _write_standard(
    ticker: str,
    rows: list[tuple[str, float]],
    ter_map: dict[str, float],
    out_dir: str,
    source_label: str,
) -> None:
    """Apply TER and write the standard CSV for *ticker*.

    A row's return is the return REALISED DURING that row's own month —
    ``price[i] / price[i-1] - 1`` — so the FIRST row (no prior price) gets
    an empty return, not the last. See the module docstring for why this
    matters (date filters, "which month was the crash" labelling).
    """
    if not rows:
        print(f"[WARN] No data for {ticker}, skipping.")
        return

    annual_ter_pct    = ter_map[ticker]
    annual_ter_dec    = annual_ter_pct / 100.0
    monthly_ter_factor = (1.0 + annual_ter_dec) ** (1.0 / 12.0)

    out_rows = []
    n = len(rows)
    for i, (date_str, price) in enumerate(rows):
        if i == 0:
            out_rows.append({
                "month_year":             date_str,
                "price_eur":              round(price, 6),
                "month_return":           "",
                "month_return_after_TER": "",
            })
        else:
            prev_price = rows[i - 1][1]
            gross_ret  = price / prev_price - 1.0
            net_ret    = (1.0 + gross_ret) / monthly_ter_factor - 1.0
            out_rows.append({
                "month_year":             date_str,
                "price_eur":              round(price, 6),
                "month_return":           round(gross_ret, 8),
                "month_return_after_TER": round(net_ret, 8),
            })

    os.makedirs(out_dir, exist_ok=True)
    out_path   = os.path.join(out_dir, f"{ticker}.csv")
    fieldnames = ["month_year", "price_eur", "month_return", "month_return_after_TER"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)

    print(
        f"[OK] {ticker} ({source_label}): {n} rows → {out_path}  "
        f"(TER={annual_ter_pct}% p.a., monthly factor={monthly_ter_factor:.8f})"
    )


# ── main ──────────────────────────────────────────────────────────────────────

def _load_ter_table(path: str) -> tuple[dict[str, float], dict[str, str]]:
    """``TER_table.csv`` → ``(ticker -> TER %, ticker -> raw-source currency)``.

    Columns are found by header name. A missing ``CURRENCY`` column/cell is
    an error rather than a silent "assume EUR" — that assumption is exactly
    how two USD series ended up in the EUR matrix.
    """
    ter_map: dict[str, float] = {}
    cur_map: dict[str, str] = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = [h.strip().upper() for h in next(reader)]
        i_ter, i_cur = header.index("TER"), header.index("CURRENCY")
        for row in reader:
            if len(row) <= max(i_ter, i_cur):
                continue
            ticker = row[0].strip()
            try:
                ter_map[ticker] = float(row[i_ter].strip())
            except ValueError:
                print(f"  [WARN] cannot parse TER for ticker '{ticker}', skipping")
                continue
            cur_map[ticker] = row[i_cur].strip().upper()
    return ter_map, cur_map


def main() -> None:
    os.makedirs(cfg.STANDARD_DIR, exist_ok=True)

    ter_map, cur_map = _load_ter_table(cfg.TER_FILE)
    fx = _load_fx(cfg.FX_FILE)
    print(f"Loaded TER table: {ter_map}")
    print(f"Source currencies: {cur_map}")
    print(f"EUR/USD: {len(fx)} month-ends\n")

    def emit(ticker, rows, label):
        rows = _to_eur(rows, cur_map[ticker], fx)
        ext = _load_extension(ticker, ter_map[ticker], fx)
        if ext is not None:
            if ticker in PREFER_EXTENSION:
                first = ext[0][0][0]
                cut = [d for d, _ in rows].index(first)   # must overlap the main source
                rows = rows[:cut + 1]
            rows = _chain_extension(rows, *ext)
            label += " + extension"
        upd = _load_update(ticker, ter_map[ticker], fx)
        if upd is not None:
            _overlap_check(rows, upd[0], upd[2])
            rows = _chain_extension(rows, *upd)
            label += " + update"
        _write_standard(ticker, rows, ter_map, cfg.STANDARD_DIR,
                        f"{label}, {cur_map[ticker]}->EUR" if cur_map[ticker] != "EUR" else label)

    # ── 1. raw_curvo ─────────────────────────────────────────────────────
    print("=== raw_curvo ===")
    for fname in sorted(os.listdir(cfg.RAW_DIR)):
        if not fname.lower().endswith(".csv"):
            continue
        ticker   = os.path.splitext(fname)[0].upper()
        raw_path = os.path.join(cfg.RAW_DIR, fname)
        if ticker not in ter_map:
            print(f"[WARN] No TER found for {ticker} (raw_curvo), skipping file.")
            continue
        emit(ticker, _parse_curvo(raw_path), "curvo")

    # ── 2. raw_msci ──────────────────────────────────────────────────────
    print("\n=== raw_msci ===")
    msci_dir = cfg.RAW_MSCI_DIR
    if not os.path.isdir(msci_dir):
        print(f"[INFO] {msci_dir} not found, skipping MSCI sources.")
    else:
        for fname in sorted(os.listdir(msci_dir)):
            ext = os.path.splitext(fname)[1].lower()
            if ext not in (".csv", ".xlsx"):
                continue
            ticker   = os.path.splitext(fname)[0].upper()
            raw_path = os.path.join(msci_dir, fname)
            if ticker not in ter_map:
                print(f"[WARN] No TER found for {ticker} (raw_msci), skipping file.")
                continue
            if ext == ".xlsx":
                rows, file_cur = _parse_msci_xlsx(raw_path)
                if file_cur and file_cur != cur_map[ticker]:
                    raise ValueError(
                        f"{fname} says Currency: {file_cur} but TER_table.csv "
                        f"says {cur_map[ticker]} for {ticker}")
            else:
                rows = _parse_msci(raw_path)
            emit(ticker, rows, "msci")

    # ── 3. BTOP50 (VAMI table, single dedicated source file) ───────────────
    print("\n=== BTOP50 ===")
    btop50_ticker = "BTOP50"
    btop50_path = os.path.join(cfg.DATA_DIR, "BTOP50_Index_historical_data 3.csv")
    if not os.path.exists(btop50_path):
        print(f"[INFO] {btop50_path} not found, skipping BTOP50.")
    elif btop50_ticker not in ter_map:
        print(f"[WARN] No TER found for {btop50_ticker}, skipping file.")
    else:
        emit(btop50_ticker, _parse_btop50_vami(btop50_path), "btop50-vami")

    print("\nDone.")


if __name__ == "__main__":
    main()
