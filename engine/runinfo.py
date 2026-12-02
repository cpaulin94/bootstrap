"""
engine.runinfo — What a research or band-search run did, as plain data.

The run scripts (``scripts/research.py``, ``scripts/band_search.py``) write
their results under ``results/<kind>/<name>/``. This module reads those
directories back and derives everything a viewer needs to SHOW the search,
not just its outcome:

* the heartbeat (``status.json``: pid, state, deadline, progress), so a run
  launched by the GUI, from a terminal or by an earlier GUI session is
  recognised as running, finished or interrupted;
* the data actually used: each asset's own history, the common window and
  which asset sets each end of it;
* the worlds: historical vs prior means per asset, the macro regime of
  every block start and how much probability each regime gets;
* the iteration stream: score per gamma, convergence of the bagged
  weights (the exact quantity the stopping rule uses), the bagged
  portfolio as it formed, and the per-generation trace of the evolutionary
  search inside each iteration.

Pure functions over files and numpy; no UI.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sqlite3
import time
from typing import Optional

import numpy as np

from engine import config as cfg

STATUS_FILE = "status.json"
KINDS = ("research", "bands")


# ═══════════════════════════════════════════════════════════════════════════
# Heartbeat
# ═══════════════════════════════════════════════════════════════════════════

def write_status(out_dir: str, **fields) -> dict:
    """Merge *fields* into ``status.json`` (atomic) and stamp ``updated``."""
    path = os.path.join(out_dir, STATUS_FILE)
    st = read_status(out_dir)
    st.update(fields)
    st["updated"] = time.time()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, path)
    return st


def read_status(out_dir: str) -> dict:
    try:
        with open(os.path.join(out_dir, STATUS_FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def pid_alive(pid: Optional[int]) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def run_state(out_dir: str) -> str:
    """``running`` | ``finished`` | ``interrupted`` (the process died without
    saying so, e.g. the Mac slept or the terminal closed)."""
    st = read_status(out_dir)
    if st.get("state") == "running":
        return "running" if pid_alive(st.get("pid")) else "interrupted"
    return "finished"


# ═══════════════════════════════════════════════════════════════════════════
# Listing
# ═══════════════════════════════════════════════════════════════════════════

def _research_meta(out_dir: str) -> tuple[Optional[dict], Optional[dict], int, Optional[float], Optional[float]]:
    db_path = os.path.join(out_dir, "research.sqlite")
    if not os.path.exists(db_path):
        return None, None, 0, None, None
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as db:
        meta = dict(db.execute("SELECT key, value FROM meta").fetchall())
        n, t0, t1 = db.execute("SELECT COUNT(*), MIN(finished), MAX(finished) FROM iterations").fetchone()
    conf = json.loads(meta["config"]) if "config" in meta else None
    args = json.loads(meta["args"]) if "args" in meta else None
    return conf, args, int(n or 0), t0, t1


def list_runs(results_dir: str = cfg.RESULTS_DIR) -> list[dict]:
    """Every run on disk, newest activity first."""
    out = []
    for kind in KINDS:
        base = os.path.join(results_dir, kind)
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            d = os.path.join(base, name)
            if not os.path.isdir(d):
                continue
            st = read_status(d)
            info = {"kind": kind, "name": name, "state": run_state(d),
                    "status": st.get("status", ""), "pid": st.get("pid"),
                    "started": st.get("started"), "deadline": st.get("deadline")}
            if kind == "research":
                conf, _, n, t0, t1 = _research_meta(d)
                if conf is None:
                    continue
                info.update(iterations=n, first=t0, last=t1, window=conf.get("window"),
                            gammas=conf["spec"]["gammas"], worlds=conf.get("worlds"),
                            n_assets=len(conf["tickers"]), se=st.get("se"),
                            converge_tol=st.get("converge_tol"))
                info["activity"] = max(x for x in (t1, st.get("updated"), 0) if x is not None)
            else:
                prop = os.path.join(d, "proposals.csv")
                conf = _band_config(d)
                info.update(proposals=_count_rows(prop), window=conf.get("window"),
                            n_assets=len(conf.get("tickers", [])),
                            bands=len(conf.get("bands", [])) or None)
                info["activity"] = max(
                    [os.path.getmtime(p) for p in (prop, os.path.join(d, "report.md")) if os.path.exists(p)]
                    + [st.get("updated") or 0])
            out.append(info)
    out.sort(key=lambda r: -(r.get("activity") or 0))
    return out


def _count_rows(path: str) -> int:
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as f:
        return max(0, sum(1 for _ in f) - 1)


# ═══════════════════════════════════════════════════════════════════════════
# Iteration-stream statistics
# ═══════════════════════════════════════════════════════════════════════════

def convergence_curve(W: np.ndarray) -> np.ndarray:
    """Stopping-rule quantity after each iteration.

    *W* is ``(n, G, A)``: the optimum of each iteration, in completion
    order. Element ``k`` of the result is ``max over (g, a) of
    sd_{ddof=1}(W[:k+1, g, a]) / sqrt(k+1)``, exactly
    :func:`engine.research.bagged_standard_error` on the first ``k+1``
    iterations (``inf`` for ``k = 0``). Computed with running sums, O(n).
    """
    W = np.asarray(W, dtype=float)
    n = W.shape[0]
    flat = W.reshape(n, -1)
    k = np.arange(1, n + 1, dtype=float)[:, None]
    s1 = np.cumsum(flat, axis=0)
    s2 = np.cumsum(flat ** 2, axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (s2 - s1 ** 2 / k) / (k - 1)
        se = np.sqrt(np.maximum(var, 0.0)) / np.sqrt(k)
    out = se.max(axis=1)
    out[0] = np.inf
    return out


def bagged_path(W: np.ndarray, checkpoints: list[int]) -> np.ndarray:
    """``(len(checkpoints), G, A)`` mean of the first ``c`` optima for each
    checkpoint ``c`` (the bagged portfolio as the run saw it form)."""
    W = np.asarray(W, dtype=float)
    cs = np.cumsum(W, axis=0)
    return np.stack([cs[c - 1] / c for c in checkpoints])


def checkpoints(n: int, max_points: int = 120) -> list[int]:
    """At most *max_points* iteration counts from 1 to *n*, denser early,
    where the bagged portfolio moves most."""
    if n <= max_points:
        return list(range(1, n + 1))
    g = np.unique(np.round(np.geomspace(1, n, max_points)).astype(int))
    return sorted(set(g.tolist()) | {n})


# ═══════════════════════════════════════════════════════════════════════════
# Data window and worlds
# ═══════════════════════════════════════════════════════════════════════════

def _ym(t: tuple[int, int]) -> str:
    return f"{t[0]}-{t[1]:02d}"


def data_coverage(tickers: list[str], date_start: Optional[str] = None,
                  date_end: Optional[str] = None) -> dict:
    """Each asset's own history and the common window they share.

    ``limits_start`` / ``limits_end`` name the asset(s) that set the window:
    the latest first month and the earliest last month.
    """
    from engine.data import load_returns

    assets = []
    for t in tickers:
        dates, _ = load_returns(t, True)
        assets.append({"ticker": t, "first": _ym(dates[0]), "last": _ym(dates[-1]),
                       "months": len(dates)})
    firsts = [a["first"] for a in assets]
    lasts = [a["last"] for a in assets]
    start = max(firsts + ([date_start] if date_start else []))
    end = min(lasts + ([date_end] if date_end else []))
    return {
        "assets": assets, "start": start, "end": end,
        "filter": [date_start, date_end],
        "limits_start": [a["ticker"] for a in assets if a["first"] == start],
        "limits_end": [a["ticker"] for a in assets if a["last"] == end],
    }


def world_summary(returns: np.ndarray, tickers: list[str], *, block: int, types: dict[str, str],
                  sharpe: float, rf: float, views: dict[str, float], regime_mix: float,
                  worlds: tuple[str, ...]) -> dict:
    """Per-asset historical vs prior means and the regime structure of the
    window, from the same functions the search uses."""
    from engine.worlds import (
        REGIME_NAMES, equal_sharpe_prior, regime_balanced_probs, regime_labels,
    )

    vol = returns.std(axis=0) * np.sqrt(12.0)
    hist_mean = returns.mean(axis=0) * 12.0
    out: dict = {
        "tickers": tickers,
        "vol": np.round(vol, 5).tolist(),
        "hist_mean": np.round(hist_mean, 5).tolist(),
        "worlds": list(worlds),
    }
    if "shrunk" in worlds:
        out["shrunk_mean"] = np.round(equal_sharpe_prior(returns, sharpe, rf), 5).tolist()
    if "views" in worlds and views:
        sh = np.array([views.get(t, sharpe) for t in tickers])
        out["views_mean"] = np.round(equal_sharpe_prior(returns, sh, rf), 5).tolist()
        out["views"] = views
    eq = [i for i, t in enumerate(tickers) if types.get(t, "").startswith("STOCK")]
    bd = [i for i, t in enumerate(tickers) if types.get(t, "") == "BOND"]
    if eq and bd:
        labels = regime_labels(returns, eq, bd, block)
        counts = np.bincount(labels, minlength=4)
        probs = (1.0 - regime_mix) / len(labels) + regime_mix * regime_balanced_probs(labels)
        out["regime"] = {
            "names": list(REGIME_NAMES),
            "labels": labels.tolist(),             # one per block start, in window order
            "counts": counts.tolist(),
            "mass_hist": (counts / counts.sum()).round(5).tolist(),
            "mass_world": [round(float(probs[labels == k].sum()), 5) for k in range(4)],
            "mix": regime_mix,
            "equity": [tickers[i] for i in eq], "bonds": [tickers[i] for i in bd],
        }
    return out


# ═══════════════════════════════════════════════════════════════════════════
# Run details
# ═══════════════════════════════════════════════════════════════════════════

def research_run_detail(out_dir: str, *, with_data: bool = True) -> dict:
    """Everything about one research run (see module docstring)."""
    from engine.data import load_type_map, preload_returns
    from engine.ledger import data_hash

    conf, args, n, t0, t1 = _research_meta(out_dir)
    if conf is None:
        raise FileNotFoundError(f"No research run in {out_dir}")
    db_path = os.path.join(out_dir, "research.sqlite")
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as db:
        rows = db.execute("SELECT b, result, finished FROM iterations ORDER BY finished, b").fetchall()
    its = [json.loads(r[1]) for r in rows]
    finished = [r[2] for r in rows]
    tickers = conf["tickers"]
    gammas = conf["spec"]["gammas"]
    st = read_status(out_dir)

    detail: dict = {
        "kind": "research", "name": os.path.basename(os.path.normpath(out_dir)),
        "state": run_state(out_dir), "status": st, "config": conf, "args": args or {},
        "tickers": tickers, "gammas": gammas, "n": n,
        "first": t0, "last": t1,
    }
    if its:
        W = np.array([it["weights"] for it in its])                     # (n, G, A)
        se = convergence_curve(W)
        cps = checkpoints(len(its))
        bp = bagged_path(W, cps)
        detail["iterations"] = {
            "b": [it["b"] for it in its],
            "t": [round(x, 1) for x in finished],
            "elapsed": [round(it.get("elapsed", 0.0), 2) for it in its],
            "score": [[round(s, 6) for s in it["score"]] for it in its],      # (n, G)
            "ce": {w: [[round(x, 6) for x in it["ce"][w]] for it in its]
                   for w in (its[0].get("ce") or {})},
            "weights": np.round(W, 4).tolist(),
            "se": [None if not np.isfinite(x) else round(float(x), 6) for x in se],
        }
        detail["bagged"] = {"checkpoints": cps, "weights": np.round(bp, 4).tolist()}
        bag = W.mean(axis=0)
        detail["final"] = {"bagged": np.round(bag, 4).tolist(),
                           "sd": np.round(W.std(axis=0), 4).tolist(),
                           "point": next((np.round(np.array(it["weights"]), 4).tolist()
                                          for it in its if it["b"] == 0), None)}
        traced = [it for it in its if it.get("trace")]
        detail["traces"] = [{"b": it["b"], "trace": it["trace"], "final": it["score"],
                             "n_finalists": it.get("n_finalists")} for it in traced[-12:]]
        detail["traced_iterations"] = len(traced)

    if with_data:
        window = conf.get("window") or [None, None]
        cov = data_coverage(tickers, window[0], window[1])
        detail["coverage"] = cov
        try:
            tk, R = preload_returns(tickers, date_start=window[0], date_end=window[1])
            detail["data_changed"] = (conf.get("data") is not None
                                      and _run_data_hash(R) != conf.get("data"))
            detail["data_now"] = data_hash(tk, R)
            detail["worlds"] = world_summary(
                R, tk, block=conf["spec"]["block"], types=load_type_map(),
                sharpe=conf.get("sharpe", 0.3), rf=conf.get("rf", 0.02),
                views=conf.get("views") or {}, regime_mix=conf.get("regime_mix", 0.5),
                worlds=tuple(conf.get("worlds", ())))
            detail["worlds"]["window_months"] = int(R.shape[0])
        except (ValueError, FileNotFoundError) as e:
            detail["data_error"] = str(e)
    return detail


def _run_data_hash(R: np.ndarray) -> str:
    """The hash ``scripts/research.py`` stores in its config (sha1 of the matrix)."""
    import hashlib
    return hashlib.sha1(R.tobytes()).hexdigest()


def _band_config(out_dir: str) -> dict:
    """``config.json`` if the run wrote one, else what the report states
    (runs made before config.json existed)."""
    p = os.path.join(out_dir, "config.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    conf: dict = {}
    rep = os.path.join(out_dir, "report.md")
    if os.path.exists(rep):
        text = open(rep, encoding="utf-8").read()
        m = re.search(r"- Universo: (.+)", text)
        if m:
            caps = re.findall(r"([A-Z0-9]+)≤(\d+)%", m.group(1))
            conf["tickers"] = [t for t, _ in caps]
            conf["hi"] = [int(v) / 100 for _, v in caps]
        m = re.search(r"Finestra storica: (\d{4}-\d{2}) → (\d{4}-\d{2})", text)
        if m:
            conf["window"] = [m.group(1), m.group(2)]
        m = re.search(r"\*\*drawdown massimo", text)
        conf["risk"] = "max_dd" if m else "p5"
        conf["bands"] = sorted({(float(a) / 100, float(b) / 100) for a, b in
                                re.findall(r"## Fascia (\d+\.\d)% – (\d+\.\d)%", text)})
        m = re.search(r"distanti almeno \*\*(\d+)%", text)
        if m:
            conf["min_turnover"] = int(m.group(1)) / 100
        m = re.search(r"([\d,]+) simulazioni per portafoglio", text)
        if m:
            conf["n_sim_final"] = int(m.group(1).replace(",", ""))
        m = re.search(r"Portafoglio attuale: (\S+)", text)
        if m:
            conf["current"] = m.group(1)
        conf["source"] = "report.md"
    return conf


def band_run_detail(out_dir: str) -> dict:
    conf = _band_config(out_dir)
    path = os.path.join(out_dir, "proposals.csv")
    props = []
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            meta = {"band_lo", "band_hi", "rank", "eff_n_types", "ret_p50", "ret_p5",
                    "max_dd_p2_monthly", "shrunk_p50"}
            for row in reader:
                w = {k: float(v) for k, v in row.items() if k not in meta and v not in ("", None)}
                props.append({
                    "band": [float(row["band_lo"]), float(row["band_hi"])], "rank": int(row["rank"]),
                    "weights": {k: v for k, v in w.items() if v > 0},
                    "eff_n_types": float(row["eff_n_types"]), "ret_p50": float(row["ret_p50"]),
                    "ret_p5": float(row["ret_p5"]), "max_dd": float(row["max_dd_p2_monthly"]),
                    "shrunk_p50": float(row["shrunk_p50"]) if row.get("shrunk_p50") else None,
                })
    detail = {"kind": "bands", "name": os.path.basename(os.path.normpath(out_dir)),
              "state": run_state(out_dir), "status": read_status(out_dir),
              "config": conf, "proposals": props}
    if conf.get("tickers"):
        w = conf.get("window") or [None, None]
        try:
            detail["coverage"] = data_coverage(conf["tickers"], w[0], w[1])
        except (ValueError, FileNotFoundError) as e:
            detail["data_error"] = str(e)
    return detail


def run_detail(kind: str, name: str, results_dir: str = cfg.RESULTS_DIR) -> dict:
    if kind not in KINDS or not re.fullmatch(r"[\w.\-]+", name):
        raise ValueError(f"bad run reference {kind}/{name}")
    d = os.path.join(results_dir, kind, name)
    return research_run_detail(d) if kind == "research" else band_run_detail(d)


def tail(path: str, n_lines: int = 40) -> list[str]:
    """Last *n_lines* of a text file (for the live log view)."""
    if not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - 64_000))
        data = f.read().decode("utf-8", errors="replace")
    return data.splitlines()[-n_lines:]
