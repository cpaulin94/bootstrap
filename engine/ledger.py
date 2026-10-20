"""
engine.ledger — The registry of every portfolio the research has found, and
the one canonical measurement that makes them comparable.

Why this exists: every research run, band search and library entry scores
its portfolios with its OWN settings (worlds, seeds, ``n_sim``, data
window). Those numbers cannot be put on one chart: CLAUDE.md's ``sim_seed``
rule forbids comparing scores computed with different draws, and a run made
before the 2026-09 EUR fix even used different data. The ledger therefore
separates two things:

``discovered``
    A portfolio some run (or the user) produced, stored once under a
    content id (:func:`portfolio_id`) with every place it came from. Nothing
    is ever deleted: a library entry that is edited becomes a NEW id and the
    old one stays, so the history of what was found is never lost.
``verified``
    The same portfolio measured under the ledger's :class:`Protocol` on the
    current data. All verified portfolios share one fixed seed and the same
    block draws (common random numbers), so their DIFFERENCES are exact
    with respect to Monte-Carlo noise, and verifying a new portfolio later
    gives bit-for-bit the numbers it would have had in the first batch
    (:func:`evaluate` draws do not depend on how many portfolios are scored).
    The measurement is keyed by ``(protocol, data hash)``: when the data or
    the protocol change, earlier measurements are kept but marked stale,
    never mixed with the new ones.

The leaderboard and the Pareto frontier (:func:`board`) only ever use
verified numbers from ONE key.
"""

from __future__ import annotations

import csv
import datetime as _dt
import hashlib
import json
import logging
import os
import sqlite3
from contextlib import nullcontext
from dataclasses import asdict, dataclass, field, replace
from typing import Callable, Optional

import numpy as np

from engine import config as cfg
from engine.metrics import effective_n_assets, effective_n_types
from engine.objective import EvalSpec, evaluate
from engine.pareto import compute_pareto
from engine.validate import baseline_portfolios, round_portfolio, simplicity_key
from engine.worlds import build_worlds, resample_history

log = logging.getLogger("bootstrap.ledger")

LEDGER_FILE = os.path.join(cfg.RESULTS_DIR, "ledger.json")
WEIGHT_DECIMALS = 4
_FORMAT_VERSION = 1


def _now() -> str:
    return _dt.datetime.now().isoformat(timespec="seconds")


# ═══════════════════════════════════════════════════════════════════════════
# Portfolio identity
# ═══════════════════════════════════════════════════════════════════════════

def canonical_weights(weights: dict[str, float], decimals: int = WEIGHT_DECIMALS) -> dict[str, float]:
    """Normalised weights on a ``10**-decimals`` grid that sum to exactly 1.

    Rounding uses the largest-remainder method, so float noise (a bagged
    mean of 0.149999999 vs 0.15) and dict order never change the result.
    Tickers are upper-cased and sorted; zero weights are dropped.
    """
    items = {str(k).strip().upper(): float(v) for k, v in weights.items() if float(v) > 0}
    total = sum(items.values())
    if total <= 0:
        raise ValueError("A portfolio needs at least one positive weight")
    tickers = sorted(items)
    units = 10 ** decimals
    raw = np.array([items[t] / total for t in tickers]) * units
    base = np.floor(raw + 1e-9)
    short = int(units - base.sum())
    order = np.argsort(-(raw - base), kind="stable")
    base[order[:short]] += 1
    return {t: round(float(b) / units, decimals) for t, b in zip(tickers, base) if b > 0}


def portfolio_id(weights: dict[str, float]) -> str:
    """Content id: equal canonical weights <=> equal id."""
    cw = canonical_weights(weights)
    blob = json.dumps(sorted(cw.items()), separators=(",", ":")).encode()
    return "p" + hashlib.sha1(blob).hexdigest()[:11]


def weights_vector(weights: dict[str, float], tickers: list[str]) -> Optional[np.ndarray]:
    """Weights in *tickers* order, or ``None`` if the portfolio holds a ticker
    outside that universe."""
    if set(weights) - set(tickers):
        return None
    return np.array([float(weights.get(t, 0.0)) for t in tickers])


def turnover(a: dict[str, float], b: dict[str, float]) -> float:
    """Share of the portfolio traded to go from *a* to *b*: ``0.5 * sum|a - b|``."""
    keys = set(a) | set(b)
    return 0.5 * sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in keys)


# ═══════════════════════════════════════════════════════════════════════════
# Verification protocol
# ═══════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class Protocol:
    """How every ledger portfolio is measured. Changing ANY field starts a
    new, separate set of measurements (see module docstring)."""
    gammas: tuple[float, ...] = (2.0, 3.0, 5.0)
    horizon_years: int = 10
    block: int = 12
    n_sim: int = 50_000             # same fidelity as band_search's final measurement
    dd_pct: float = 2.0
    aggregate: str = "min"
    worlds: tuple[str, ...] = ("hist", "shrunk", "views", "regime")
    sharpe: float = 0.3
    rf: float = 0.02
    views: tuple[tuple[str, float], ...] = (("GOLD", 0.1),)
    regime_mix: float = 0.5
    n_histories: int = 150          # same as the research report's --val-histories
    history_n_sim: int = 1500
    history_block: int = 24
    seed: int = 20_260_923            # distinct from every research/band seed
    tolerance: float = 0.001          # equivalence: 0.1 pp/year of mean robust score
    universe: tuple[str, ...] = ()    # () = the tickers of search.csv
    date_start: Optional[str] = None
    date_end: Optional[str] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["views"] = {k: v for k, v in self.views}
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Protocol":
        d = dict(d)
        known = set(cls.__dataclass_fields__)
        d = {k: v for k, v in d.items() if k in known}
        if "views" in d and isinstance(d["views"], dict):
            d["views"] = tuple(sorted((str(k).upper(), float(v)) for k, v in d["views"].items()))
        for k in ("gammas", "worlds", "universe"):
            if k in d:
                d[k] = tuple(d[k])
        if "views" in d:
            d["views"] = tuple(tuple(x) for x in d["views"])
        return cls(**d)

    @property
    def key(self) -> str:
        blob = json.dumps(self.to_dict(), sort_keys=True).encode()
        return hashlib.sha1(blob).hexdigest()[:10]

    def eval_spec(self, n_sim: Optional[int] = None) -> EvalSpec:
        return EvalSpec(gammas=tuple(self.gammas), n_sim=n_sim or self.n_sim,
                        horizon_years=self.horizon_years, block=self.block,
                        dd_pct=self.dd_pct, aggregate=self.aggregate)


def gamma_tag(g: float) -> str:
    return f"g{g:g}"


def metric_catalog(protocol: Protocol, tickers: list[str]) -> list[dict]:
    """Every metric a verified portfolio carries, with how to read it.

    ``direction`` is what is BETTER (``max``/``min``); ``unit`` tells the UI
    how to format it (``pct`` = a fraction shown as %, ``ratio``, ``count``).
    """
    hz = protocol.horizon_years
    bad = f"{100 - protocol.dd_pct:g}" if protocol.dd_pct else ""
    out = [
        dict(key="ret_p50", group="Storia reale", unit="pct", direction="max",
             label=f"Rendimento mediano {hz}a",
             help=f"Rendimento annuo mediano a {hz} anni nella storia reale (block bootstrap)."),
        dict(key="ret_p5", group="Storia reale", unit="pct", direction="max",
             label=f"Rendimento 5% peggiore {hz}a",
             help="Rendimento annuo nel 5% degli scenari peggiori, storia reale."),
        dict(key="max_dd", group="Storia reale", unit="pct", direction="min",
             label=f"Drawdown max (p{bad})",
             help=f"Massimo calo dal picco nel {protocol.dd_pct:g}% degli scenari peggiori, "
                  "misurato mese per mese."),
    ]
    for w in protocol.worlds:
        if w == "hist":
            continue
        out.append(dict(key=f"p50_{w}", group="Mondi", unit="pct", direction="max",
                        label=f"Mediano · mondo {w}",
                        help=f"Rendimento annuo mediano nel mondo '{w}'."))
    for g in protocol.gammas:
        t = gamma_tag(g)
        out += [
            dict(key=f"rs_mean_{t}", group=f"Score robusto γ={g:g}", unit="pct", direction="max",
                 label=f"Score medio γ={g:g}",
                 help="Equivalente certo nel mondo peggiore, in media su storie ricampionate. "
                      "È il criterio di scelta del bot."),
            dict(key=f"rs_p10_{t}", group=f"Score robusto γ={g:g}", unit="pct", direction="max",
                 label=f"Score 10° pct γ={g:g}",
                 help="Score robusto nella storia ricampionata al 10° percentile: "
                      "quanto può andare male se i parametri sono sfortunati."),
            dict(key=f"score_{t}", group=f"Score robusto γ={g:g}", unit="pct", direction="max",
                 label=f"Score storia reale γ={g:g}",
                 help="Equivalente certo nel mondo peggiore, sulla sola storia reale."),
        ]
        for w in protocol.worlds:
            out.append(dict(key=f"ce_{w}_{t}", group=f"Score robusto γ={g:g}", unit="pct",
                            direction="max", label=f"CE {w} γ={g:g}",
                            help=f"Equivalente certo nel mondo '{w}'."))
    out += [
        dict(key="rs_p50_med", group="Storie ricampionate", unit="pct", direction="max",
             label="Mediano · storie ricampionate",
             help="Mediana, sulle storie ricampionate, del rendimento mediano."),
        dict(key="rs_p50_p10", group="Storie ricampionate", unit="pct", direction="max",
             label="Mediano · 10° pct storie",
             help="Il rendimento mediano nella storia ricampionata al 10° percentile."),
        dict(key="rs_dd_med", group="Storie ricampionate", unit="pct", direction="min",
             label="Drawdown · storie ricampionate",
             help="Mediana sulle storie ricampionate del drawdown (fine blocco, sottostima)."),
        dict(key="n_assets", group="Struttura", unit="count", direction="min",
             label="Asset ≥2%", help="Numero di asset con peso almeno del 2%."),
        dict(key="eff_n_assets", group="Struttura", unit="ratio", direction="max",
             label="Asset effettivi", help="exp(entropia) dei pesi."),
        dict(key="eff_n_types", group="Struttura", unit="ratio", direction="max",
             label="Classi effettive", help="exp(entropia) dei pesi sommati per classe (TYPE)."),
        dict(key="ter", group="Struttura", unit="pct", direction="min",
             label="TER medio", help="TER ponderato per i pesi."),
        dict(key="turnover", group="Struttura", unit="pct", direction="min",
             label="Da spostare rispetto all'attuale",
             help="Quota di portafoglio da scambiare per passare dal portafoglio attuale a questo."),
    ]
    for t in tickers:
        out.append(dict(key=f"w_{t}", group="Pesi", unit="pct", direction="min",
                        label=f"Peso {t}", help=f"Peso di {t} nel portafoglio."))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# Measurement
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class VerifyContext:
    """Everything a verification needs, loaded once."""
    protocol: Protocol
    tickers: list[str]
    returns: np.ndarray           # (T, A) after-TER monthly, common window
    window: tuple[str, str]
    data_hash: str
    lo: np.ndarray                # search-space bounds, for the baselines
    hi: np.ndarray
    types: dict[str, str]
    ter: np.ndarray

    @property
    def key(self) -> str:
        return verification_key(self.protocol, self.data_hash)

    def build(self, history: np.ndarray):
        p = self.protocol
        return build_worlds(history, self.tickers, p.block, types=self.types,
                            include=tuple(p.worlds), sharpe=p.sharpe, rf=p.rf,
                            views=dict(p.views), regime_mix=p.regime_mix)


def verification_key(protocol: Protocol, data_hash: str) -> str:
    return hashlib.sha1(f"{protocol.key}|{data_hash}".encode()).hexdigest()[:12]


def data_hash(tickers: list[str], returns: np.ndarray) -> str:
    h = hashlib.sha1(",".join(tickers).encode())
    h.update(np.ascontiguousarray(returns, dtype=np.float64).tobytes())
    return h.hexdigest()[:16]


def make_context(protocol: Protocol) -> VerifyContext:
    """Load the protocol's universe on its common window (disk I/O)."""
    from engine.data import (
        _load_and_filter, align_on_common_dates, load_ter_map, load_type_map,
    )
    from engine.search import load_search_space

    space = {s["ticker"]: s for s in load_search_space(cfg.SEARCH_CSV)}
    tickers = sorted(protocol.universe or space)
    per = {t: _load_and_filter(t, True, protocol.date_start, protocol.date_end) for t in tickers}
    R, months = align_on_common_dates(per, tickers)
    lo = np.array([space[t]["lo"] if t in space else 0.0 for t in tickers])
    hi = np.array([space[t]["hi"] if t in space else 1.0 for t in tickers])
    ter_map = load_ter_map()
    return VerifyContext(
        protocol=protocol, tickers=tickers, returns=R,
        window=(f"{months[0][0]}-{months[0][1]:02d}", f"{months[-1][0]}-{months[-1][1]:02d}"),
        data_hash=data_hash(tickers, R), lo=lo, hi=hi, types=load_type_map(),
        ter=np.array([ter_map.get(t, 0.0) for t in tickers]),
    )


def measure(ctx: VerifyContext, W: np.ndarray,
            progress: Optional[Callable[[int, int], None]] = None,
            stop: Optional[Callable[[], bool]] = None) -> Optional[list[dict]]:
    """Protocol metrics for every row of *W* (``(N, A)`` in ``ctx.tickers``
    order). Returns ``None`` if *stop* asked to cancel.

    Every random draw depends only on the protocol seed (never on N), so
    measuring a portfolio alone or inside a batch gives identical numbers.
    """
    p = ctx.protocol
    W = np.atleast_2d(np.asarray(W, dtype=float))
    N = W.shape[0]
    spec = p.eval_spec()
    worlds = ctx.build(ctx.returns)
    names = [w.name for w in worlds]
    steps = p.n_histories + 2
    done = 0

    ev = evaluate(W, worlds, spec, p.seed)
    done += 1
    if progress:
        progress(done, steps)
    k_hist = names.index("hist") if "hist" in names else 0
    ev_m = evaluate(W, [worlds[k_hist]], replace(spec, gammas=(spec.gammas[0],)),
                    p.seed + 1, monthly=True)
    done += 1
    if progress:
        progress(done, steps)

    H = p.n_histories
    rs_score = np.empty((H, len(p.gammas), N))
    rs_p50 = np.empty((H, N))
    rs_dd = np.empty((H, N))
    spec_h = p.eval_spec(p.history_n_sim)
    for b in range(H):
        if stop and stop():
            return None
        h = resample_history(ctx.returns, np.random.default_rng([p.seed, 7919, b]), p.history_block)
        wb = ctx.build(h)
        e = evaluate(W, wb, spec_h, p.seed + 104_729 * (b + 1))
        kb = [w.name for w in wb].index("hist") if "hist" in names else 0
        rs_score[b] = e.score
        rs_p50[b] = e.ret_p50[kb]
        rs_dd[b] = e.max_dd[kb]
        done += 1
        if progress:
            progress(done, steps)

    out = []
    for i in range(N):
        w = W[i]
        m = {
            "ret_p50": ev.ret_p50[k_hist, i],
            "ret_p5": ev.ret_p5[k_hist, i],
            "max_dd": ev_m.max_dd[0, i],
        }
        for k, wn in enumerate(names):
            if wn != "hist":
                m[f"p50_{wn}"] = ev.ret_p50[k, i]
        for gi, g in enumerate(p.gammas):
            t = gamma_tag(g)
            m[f"score_{t}"] = ev.score[gi, i]
            m[f"rs_mean_{t}"] = rs_score[:, gi, i].mean()
            m[f"rs_p10_{t}"] = np.percentile(rs_score[:, gi, i], 10)
            m[f"rs_p90_{t}"] = np.percentile(rs_score[:, gi, i], 90)
            for k, wn in enumerate(names):
                m[f"ce_{wn}_{t}"] = ev.ce[k, gi, i]
        m["rs_p50_med"] = np.median(rs_p50[:, i])
        m["rs_p50_p10"] = np.percentile(rs_p50[:, i], 10)
        m["rs_p50_p90"] = np.percentile(rs_p50[:, i], 90)
        m["rs_dd_med"] = np.median(rs_dd[:, i])
        m["n_assets"] = int((w >= 0.02).sum())
        m["eff_n_assets"] = effective_n_assets(w)
        m["eff_n_types"] = effective_n_types(w, ctx.tickers)
        m["ter"] = float(w @ ctx.ter)
        out.append({k: (round(float(v), 7) if not isinstance(v, int) else v) for k, v in m.items()})
    return out


# ═══════════════════════════════════════════════════════════════════════════
# The registry
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class Ledger:
    path: str
    protocol: Protocol = field(default_factory=Protocol)
    current: Optional[str] = None                  # library name of the portfolio held now
    portfolios: dict[str, dict] = field(default_factory=dict)
    verifications: dict[str, dict] = field(default_factory=dict)

    # ── persistence ──────────────────────────────────────────────────────
    @classmethod
    def load(cls, path: str = LEDGER_FILE) -> "Ledger":
        if not os.path.exists(path):
            return cls(path)
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        return cls(path, Protocol.from_dict(raw.get("protocol", {})), raw.get("current"),
                   raw.get("portfolios", {}), raw.get("verifications", {}))

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        blob = {"version": _FORMAT_VERSION, "protocol": self.protocol.to_dict(),
                "current": self.current, "portfolios": self.portfolios,
                "verifications": self.verifications}
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(blob, f, indent=1, ensure_ascii=False, sort_keys=False)
            f.write("\n")
        os.replace(tmp, self.path)

    # ── discovered portfolios ────────────────────────────────────────────
    def add(self, weights: dict[str, float], source: dict, label: Optional[str] = None) -> tuple[str, bool]:
        """Register *weights* found by *source* (``kind``, ``run``, ``detail``,
        optional ``found`` timestamp). Returns ``(id, is_new)``. Adding the
        same portfolio from the same source twice is a no-op."""
        cw = canonical_weights(weights)
        pid = portfolio_id(cw)
        src = {"kind": source["kind"], "run": source.get("run", ""),
               "detail": source.get("detail", ""), "found": source.get("found") or _now()}
        entry = self.portfolios.get(pid)
        if entry is None:
            self.portfolios[pid] = {
                "weights": cw, "label": label or _default_label(src),
                "first_seen": src["found"], "sources": [src], "starred": False, "note": "",
            }
            return pid, True
        if not any(s["kind"] == src["kind"] and s["run"] == src["run"] and s["detail"] == src["detail"]
                   for s in entry["sources"]):
            entry["sources"].append(src)
            entry["first_seen"] = min(entry["first_seen"], src["found"])
        return pid, False

    def set_star(self, pid: str, starred: bool) -> None:
        self.portfolios[pid]["starred"] = bool(starred)

    def set_note(self, pid: str, note: str) -> None:
        self.portfolios[pid]["note"] = str(note)

    # ── verified measurements ────────────────────────────────────────────
    def verification(self, key: str) -> Optional[dict]:
        return self.verifications.get(key)

    def pending(self, ctx: VerifyContext) -> list[str]:
        """Ids that can be verified under *ctx* and are not yet."""
        done = (self.verifications.get(ctx.key) or {}).get("results", {})
        return [pid for pid, e in self.portfolios.items()
                if pid not in done and weights_vector(e["weights"], ctx.tickers) is not None]

    def record(self, ctx: VerifyContext, pids: list[str], metrics: list[dict]) -> None:
        v = self.verifications.setdefault(ctx.key, {
            "protocol": ctx.protocol.to_dict(), "protocol_key": ctx.protocol.key,
            "data_hash": ctx.data_hash, "window": list(ctx.window), "tickers": ctx.tickers,
            "months": int(ctx.returns.shape[0]), "created": _now(), "results": {},
        })
        stamp = _now()
        for pid, m in zip(pids, metrics):
            v["results"][pid] = {**m, "verified_at": stamp}
        v["updated"] = stamp

    def status_of(self, pid: str, ctx_key: str, tickers: list[str]) -> str:
        """``verified`` | ``pending`` | ``stale`` (only older measurements) |
        ``outside`` (holds a ticker outside the protocol universe)."""
        if pid in (self.verifications.get(ctx_key) or {}).get("results", {}):
            return "verified"
        if weights_vector(self.portfolios[pid]["weights"], tickers) is None:
            return "outside"
        if any(pid in v.get("results", {}) for v in self.verifications.values()):
            return "stale"
        return "pending"


def _default_label(src: dict) -> str:
    if src["kind"] in ("library", "baseline", "manual"):
        return src["detail"] or src["run"]
    return f"{src['run']} · {src['detail']}" if src["detail"] else src["run"]


def verify_pending(ledger: Ledger, ctx: VerifyContext, *, chunk: int = 200,
                   progress: Optional[Callable[[int, int], None]] = None,
                   stop: Optional[Callable[[], bool]] = None, lock=None) -> int:
    """Measure every pending portfolio, *chunk* at a time, recording (and
    saving) after each chunk so a cancel never loses finished work.
    Returns how many were verified.

    *lock* (any context manager) guards every read and write of *ledger*;
    the measurement itself runs outside it, so readers are never blocked
    for long."""
    lock = lock or nullcontext()
    with lock:
        pids = ledger.pending(ctx)
    n_done = 0
    for c0 in range(0, len(pids), chunk):
        part = pids[c0:c0 + chunk]
        with lock:
            W = np.array([weights_vector(ledger.portfolios[p]["weights"], ctx.tickers) for p in part])

        def prog(d, s, _c0=c0, _n=len(part)):
            if progress:
                progress(_c0 + int(_n * d / s), len(pids))

        metrics = measure(ctx, W, progress=prog, stop=stop)
        if metrics is None:
            break
        with lock:
            ledger.record(ctx, part, metrics)
            ledger.save()
        n_done += len(part)
    return n_done


# ═══════════════════════════════════════════════════════════════════════════
# Harvesting runs into the ledger
# ═══════════════════════════════════════════════════════════════════════════

def _iso(ts: Optional[float]) -> str:
    if not ts:
        return _now()
    return _dt.datetime.fromtimestamp(ts).isoformat(timespec="seconds")


def harvest_research_run(ledger: Ledger, out_dir: str) -> int:
    """Bagged (raw and rounded) and real-history optimum per gamma of a
    FINISHED research run. A running run is skipped: its bagged portfolio is
    still moving, and harvesting it would fill the ledger with drafts."""
    from engine.runinfo import run_state

    db_path = os.path.join(out_dir, "research.sqlite")
    if not os.path.exists(db_path) or run_state(out_dir) == "running":
        return 0
    name = os.path.basename(os.path.normpath(out_dir))
    with sqlite3.connect(db_path) as db:
        row = db.execute("SELECT value FROM meta WHERE key='config'").fetchone()
        its = db.execute("SELECT b, result, finished FROM iterations ORDER BY b").fetchall()
    if not row or not its:
        return 0
    conf = json.loads(row[0])
    tickers = conf["tickers"]
    lo, hi = np.array(conf["lo"]), np.array(conf["hi"])
    gammas = conf["spec"]["gammas"]
    W = np.array([json.loads(r[1])["weights"] for r in its])      # (n, G, A)
    found = _iso(max(r[2] for r in its))
    bag = W.mean(axis=0)
    point = next((np.array(json.loads(r[1])["weights"]) for r in its if r[0] == 0), None)
    new = 0
    for g, gam in enumerate(gammas):
        cands = [(f"bagged γ={gam:g}", bag[g]),
                 (f"bagged γ={gam:g} arrotondato", round_portfolio(bag[g], lo, hi))]
        if point is not None:
            cands.append((f"ottimo storia reale γ={gam:g}", point[g]))
        for detail, w in cands:
            _, is_new = ledger.add(dict(zip(tickers, w)),
                                   {"kind": "research", "run": name, "detail": detail, "found": found})
            new += is_new
    return new


def harvest_band_run(ledger: Ledger, out_dir: str) -> int:
    path = os.path.join(out_dir, "proposals.csv")
    if not os.path.exists(path):
        return 0
    name = os.path.basename(os.path.normpath(out_dir))
    found = _iso(os.path.getmtime(path))
    new = 0
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        meta = {"band_lo", "band_hi", "rank", "eff_n_types", "ret_p50", "ret_p5",
                "max_dd_p2_monthly", "shrunk_p50"}
        for row in reader:
            w = {k: float(v) for k, v in row.items() if k not in meta and v not in ("", None)}
            detail = (f"fascia {float(row['band_lo']) * 100:.1f}–{float(row['band_hi']) * 100:.1f}% "
                      f"#{row['rank']}")
            _, is_new = ledger.add(w, {"kind": "bands", "run": name, "detail": detail, "found": found})
            new += is_new
    return new


def harvest_library(ledger: Ledger, library: dict[str, dict]) -> int:
    new = 0
    for name, pf in library.items():
        if isinstance(pf, dict) and pf and sum(float(v) for v in pf.values()) > 0:
            _, is_new = ledger.add(pf, {"kind": "library", "run": "libreria", "detail": name})
            new += is_new
    return new


def harvest_baselines(ledger: Ledger, ctx: VerifyContext) -> int:
    new = 0
    for name, w in baseline_portfolios(ctx.returns, ctx.lo, ctx.hi).items():
        _, is_new = ledger.add(dict(zip(ctx.tickers, w)),
                               {"kind": "baseline", "run": "baseline", "detail": name})
        new += is_new
    return new


def harvest_all(ledger: Ledger, results_dir: str = cfg.RESULTS_DIR,
                library: Optional[dict] = None) -> dict[str, int]:
    """Idempotent: register everything every finished run produced."""
    counts = {"research": 0, "bands": 0, "library": 0}
    for kind, fn in (("research", harvest_research_run), ("bands", harvest_band_run)):
        base = os.path.join(results_dir, kind)
        if os.path.isdir(base):
            for name in sorted(os.listdir(base)):
                d = os.path.join(base, name)
                if os.path.isdir(d):
                    counts[kind] += fn(ledger, d)
    if library:
        counts["library"] = harvest_library(ledger, library)
    return counts


# ═══════════════════════════════════════════════════════════════════════════
# Leaderboard and Pareto frontier
# ═══════════════════════════════════════════════════════════════════════════

_OPS = {"<=": np.less_equal, ">=": np.greater_equal, "<": np.less, ">": np.greater}


def board(
    ledger: Ledger,
    ctx_key: str,
    tickers: list[str],
    *,
    objectives: list[tuple[str, str]],
    filters: list[tuple[str, str, float]] = (),
    rank_by: Optional[str] = None,
    equiv_gamma: Optional[float] = None,
    current_weights: Optional[dict[str, float]] = None,
    only_starred: bool = False,
) -> dict:
    """The verified portfolios under *ctx_key*, with the Pareto frontier on
    *objectives* (``[(metric, "max"|"min"), ...]``) among those passing
    *filters* (``[(metric, op, value)]``).

    Also marks the equivalence set: portfolios whose mean robust score
    (``rs_mean`` at *equiv_gamma*) is within the protocol tolerance of the
    best one passing the filters, and among them the recommended one, the
    simplest by :func:`engine.validate.simplicity_key`. Same rule as the
    research bot, but over everything ever found.
    """
    v = ledger.verifications.get(ctx_key) or {}
    results = v.get("results", {})
    protocol = ledger.protocol
    rows = []
    for pid, m in results.items():
        e = ledger.portfolios.get(pid)
        if e is None:
            continue
        metrics = dict(m)
        metrics["turnover"] = turnover(current_weights, e["weights"]) if current_weights else None
        for t in tickers:
            metrics[f"w_{t}"] = e["weights"].get(t, 0.0)
        rows.append({"id": pid, "label": e["label"], "weights": e["weights"],
                     "sources": e["sources"], "first_seen": e["first_seen"],
                     "starred": e.get("starred", False), "note": e.get("note", ""),
                     "metrics": metrics})
    current_id = portfolio_id(current_weights) if current_weights else None

    def col(key: str, subset) -> np.ndarray:
        return np.array([np.nan if r["metrics"].get(key) is None else r["metrics"][key]
                         for r in subset], dtype=float)

    keep = np.ones(len(rows), dtype=bool)
    for key, op, val in filters:
        if op not in _OPS:
            raise ValueError(f"Unknown filter operator {op!r}")
        c = col(key, rows)
        keep &= np.where(np.isnan(c), False, _OPS[op](c, float(val)))
    if only_starred:
        keep &= np.array([r["starred"] or r["id"] == current_id for r in rows], dtype=bool)
    for r, k in zip(rows, keep):
        r["passes"] = bool(k)
        r["frontier"] = False
        r["equivalent"] = False
        r["recommended"] = False
        r["current"] = r["id"] == current_id

    kept = [r for r in rows if r["passes"]]
    if kept and objectives:
        data = np.column_stack([col(k, kept) for k, _ in objectives])
        ok = ~np.isnan(data).any(axis=1)
        idx = np.flatnonzero(ok)
        if len(idx):
            dirs = ["maximize" if d == "max" else "minimize" for _, d in objectives]
            for j in compute_pareto(data[idx], dirs):
                kept[idx[j]]["frontier"] = True

    g = equiv_gamma if equiv_gamma is not None else (protocol.gammas[len(protocol.gammas) // 2]
                                                     if protocol.gammas else 3.0)
    ekey = f"rs_mean_{gamma_tag(g)}"
    best = None
    if kept:
        s = col(ekey, kept)
        if np.isfinite(s).any():
            best = float(np.nanmax(s))
            eq = [r for r, x in zip(kept, s) if np.isfinite(x) and x >= best - protocol.tolerance]
            for r in eq:
                r["equivalent"] = True
            ter = None
            cur = (np.array([current_weights.get(t, 0.0) for t in tickers])
                   if current_weights else None)

            def key(r):
                w = np.array([r["weights"].get(t, 0.0) for t in tickers])
                return simplicity_key(w, ter, cur)
            min(eq, key=key)["recommended"] = True

    rank_key = rank_by or ekey
    rdir = next((d for k, d in objectives if k == rank_key), None)
    if rdir is None:
        rdir = "min" if rank_key in ("max_dd", "rs_dd_med", "n_assets", "ter", "turnover") \
            or rank_key.startswith("w_") else "max"
    sign = -1 if rdir == "max" else 1

    def sort_key(r):
        x = r["metrics"].get(rank_key)
        return (not r["passes"], x is None, sign * (x if x is not None else 0.0))
    rows.sort(key=sort_key)
    rank = 0
    for r in rows:
        if r["passes"]:
            rank += 1
            r["rank"] = rank
        else:
            r["rank"] = None
    return {"rows": rows, "rank_by": rank_key, "rank_dir": rdir, "equiv_gamma": g,
            "equiv_metric": ekey, "best_equiv": best, "tolerance": protocol.tolerance,
            "n_pass": len(kept), "n_frontier": sum(r["frontier"] for r in rows)}
