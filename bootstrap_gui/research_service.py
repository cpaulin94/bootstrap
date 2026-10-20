"""bootstrap_gui.research_service — the research dashboard's backend, without Tk.

One :class:`ResearchService` owns the ledger (``results/ledger.json``) and
answers the dashboard's JSON API (:meth:`ResearchService.handle`). It is
used by the Research panel in the GUI and by ``scripts/ledger.py serve``
alike, so the dashboard behaves the same with or without the desktop app.

Threading: the HTTP server calls :meth:`handle` from its own threads while a
verification job writes the ledger from another. Every ledger access goes
through ``self.lock``; the long measurement runs outside it.

All numbers come from :mod:`engine.ledger` and :mod:`engine.runinfo`; this
module only routes, caches and serialises.
"""

from __future__ import annotations

import logging
import math
import os
import threading
import time
from typing import Any, Callable, Optional

from engine import config as cfg
from engine import ledger as L
from engine import runinfo
from engine.data import load_type_map
from bootstrap_gui import research_runs

log = logging.getLogger("bootstrap.gui.research")

# Asset classes for the composition bars (TYPE in TER_table.csv -> class).
# Seven classes, so every composition stays inside the validated palette.
ASSET_CLASSES = [
    ("equity", "Azionario globale", ("STOCK",)),
    ("factor", "Fattori e settori", ("MOMENTUM", "VALUE", "MIN_VOL", "CONSUMER_STAPLES")),
    ("region", "Regioni", ("STOCK_PACIFIC", "STOCK_EMERGING")),
    ("bond", "Obbligazioni", ("BOND",)),
    ("gold", "Oro", ("GOLD",)),
    ("realestate", "Immobiliare", ("REAL_ESTATE",)),
    ("cta", "Managed futures", ("CTA",)),
]


def asset_classes(tickers: list[str]) -> dict:
    types = load_type_map()
    by_type = {t: key for key, _, ts in ASSET_CLASSES for t in ts}
    return {
        "classes": [{"key": k, "label": lab} for k, lab, _ in ASSET_CLASSES],
        "ticker_class": {t: by_type.get(types.get(t, ""), "factor") for t in tickers},
        "ticker_type": {t: types.get(t, "") for t in tickers},
    }


def _data_stamp() -> tuple:
    """(name, mtime, size) of every file a verification context reads."""
    files = [cfg.SEARCH_CSV, cfg.TER_FILE]
    try:
        files += [os.path.join(cfg.STANDARD_DIR, f) for f in sorted(os.listdir(cfg.STANDARD_DIR))]
    except OSError:
        pass
    out = []
    for f in files:
        try:
            st = os.stat(f)
            out.append((f, st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((f, None, None))
    return tuple(out)


def _clean(x: Any) -> Any:
    """JSON-safe: NaN/inf -> None, tuples -> lists, recursively."""
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if hasattr(x, "item") and callable(x.item):          # numpy scalar
        return _clean(x.item())
    return x


class ResearchService:
    def __init__(
        self,
        *,
        results_dir: str = cfg.RESULTS_DIR,
        ledger_path: Optional[str] = None,
        library_get: Callable[[], dict] = dict,
        library_add: Optional[Callable[[str, dict], None]] = None,
    ):
        self.results_dir = results_dir
        self.lock = threading.RLock()
        self.ledger = L.Ledger.load(ledger_path or os.path.join(results_dir, "ledger.json"))
        self.library_get = library_get
        self.library_add = library_add
        self._ctx: Optional[L.VerifyContext] = None
        self._ctx_stamp: Optional[tuple] = None
        self.version = 1
        self.job: dict = {"state": "idle"}
        self._job_stop = threading.Event()
        self._job_thread: Optional[threading.Thread] = None
        self._detail_cache: dict[tuple, tuple[float, dict]] = {}

    # ── context (current data under the ledger protocol) ────────────────
    def ctx(self, force: bool = False) -> L.VerifyContext:
        """The current data under the ledger protocol. Reloaded only when a
        data file changed on disk (``preprocess.py``, a new ``search.csv``):
        that changes the hash and therefore the verification key. Checking
        is a few ``stat`` calls, so callers may ask as often as they like."""
        stamp = _data_stamp()
        if force or self._ctx is None or stamp != self._ctx_stamp:
            with self.lock:
                level = logging.getLogger("bootstrap.data").level
                logging.getLogger("bootstrap.data").setLevel(logging.WARNING)
                try:
                    new = L.make_context(self.ledger.protocol)
                finally:
                    logging.getLogger("bootstrap.data").setLevel(level)
                if self._ctx is None or new.key != self._ctx.key:
                    self.version += 1
                self._ctx = new
                self._ctx_stamp = stamp
        return self._ctx

    def bump(self) -> None:
        self.version += 1

    # ── harvesting and verification ─────────────────────────────────────
    def harvest(self) -> dict[str, int]:
        """Register every finished run, the library and the baselines."""
        ctx = self.ctx()
        with self.lock:
            counts = L.harvest_all(self.ledger, self.results_dir, self.library_get() or {})
            counts["baseline"] = L.harvest_baselines(self.ledger, ctx)
            if self.ledger.current is None and "real_love_corr" in (self.library_get() or {}):
                self.ledger.current = "real_love_corr"
            if any(counts.values()) or not os.path.exists(self.ledger.path):
                self.ledger.save()
                self.bump()
        return counts

    def pending_count(self) -> int:
        ctx = self.ctx()
        with self.lock:
            return len(self.ledger.pending(ctx))

    def verify(self, *, result_queue=None, stop_event: Optional[threading.Event] = None) -> int:
        """Measure every pending portfolio. Signature matches
        :class:`bootstrap_gui.runner_mixin.BackgroundJobMixin` targets
        (progress tuples go to *result_queue*)."""
        ctx = self.ctx()
        stop_event = stop_event or self._job_stop
        t0 = time.time()
        self.job = {"state": "running", "done": 0, "total": self.pending_count(), "started": t0}
        self.bump()

        def progress(done: int, total: int) -> None:
            self.job.update(done=done, total=total)
            self.bump()
            if result_queue is not None:
                result_queue.put(("progress", done, total))

        try:
            n = L.verify_pending(self.ledger, ctx, progress=progress,
                                 stop=stop_event.is_set, lock=self.lock)
            self.job = {"state": "idle", "last": {"verified": n, "seconds": round(time.time() - t0, 1),
                                                   "at": time.time()}}
        except Exception as e:  # surfaced in the dashboard and re-raised for the caller
            self.job = {"state": "error", "error": str(e)}
            raise
        finally:
            self.bump()
        return n

    def start_verify_thread(self) -> bool:
        """For the standalone server (the GUI uses BackgroundJobMixin)."""
        if self._job_thread and self._job_thread.is_alive():
            return False
        self._job_stop.clear()
        self._job_thread = threading.Thread(target=self._safe_verify, daemon=True)
        self._job_thread.start()
        return True

    def _safe_verify(self) -> None:
        try:
            self.verify()
        except Exception:
            log.error("[RESEARCH] verification failed", exc_info=True)

    # ── API payloads ─────────────────────────────────────────────────────
    def current_weights(self) -> Optional[dict]:
        name = self.ledger.current
        pf = (self.library_get() or {}).get(name) if name else None
        return L.canonical_weights(pf) if pf else None

    def state(self) -> dict:
        ctx = self.ctx()
        with self.lock:
            led = self.ledger
            counts = {"discovered": len(led.portfolios), "verified": 0, "pending": 0,
                      "stale": 0, "outside": 0}
            for pid in led.portfolios:
                counts[led.status_of(pid, ctx.key, ctx.tickers)] += 1
            older = [{"key": k, "window": v.get("window"), "data_hash": v.get("data_hash"),
                      "protocol_key": v.get("protocol_key"), "n": len(v.get("results", {})),
                      "updated": v.get("updated")}
                     for k, v in led.verifications.items() if k != ctx.key]
            cur = self.current_weights()
            return _clean({
                "version": self.version,
                "data": {"window": ctx.window, "months": int(ctx.returns.shape[0]),
                         "tickers": ctx.tickers, "data_hash": ctx.data_hash, "key": ctx.key},
                "protocol": led.protocol.to_dict(), "protocol_key": led.protocol.key,
                "counts": counts, "older_verifications": older,
                "current": led.current, "current_id": L.portfolio_id(cur) if cur else None,
                "library": sorted((self.library_get() or {}).keys()),
                "job": self.job, "runs": runinfo.list_runs(self.results_dir),
            })

    def board(self, body: dict) -> dict:
        ctx = self.ctx()
        objectives = [(str(k), str(d)) for k, d in body.get("objectives", [])]
        filters = [(str(k), str(op), float(v)) for k, op, v in body.get("filters", [])]
        with self.lock:
            out = L.board(self.ledger, ctx.key, ctx.tickers, objectives=objectives, filters=filters,
                          rank_by=body.get("rank_by"), equiv_gamma=body.get("equiv_gamma"),
                          current_weights=self.current_weights(),
                          only_starred=bool(body.get("only_starred")))
            v = self.ledger.verifications.get(ctx.key) or {}
            out["verified_at"] = v.get("updated")
        out["catalog"] = L.metric_catalog(self.ledger.protocol, ctx.tickers)
        out["tickers"] = ctx.tickers
        out["assets"] = asset_classes(ctx.tickers)
        out["current_weights"] = self.current_weights()
        out["key"] = ctx.key
        return _clean(out)

    def portfolio(self, pid: str) -> dict:
        ctx = self.ctx()
        with self.lock:
            e = self.ledger.portfolios.get(pid)
            if e is None:
                raise KeyError(pid)
            history = [{"key": k, "current": k == ctx.key, "window": v.get("window"),
                        "data_hash": v.get("data_hash"), "protocol_key": v.get("protocol_key"),
                        "metrics": v["results"][pid]}
                       for k, v in self.ledger.verifications.items() if pid in v.get("results", {})]
            status = self.ledger.status_of(pid, ctx.key, ctx.tickers)
            cur = self.current_weights()
            return _clean({"id": pid, **e, "status": status, "history": history,
                           "turnover": L.turnover(cur, e["weights"]) if cur else None,
                           "assets": asset_classes(sorted(e["weights"]))})

    def run(self, kind: str, name: str) -> dict:
        d = os.path.join(self.results_dir, kind, name)
        stamp = runinfo.read_status(d).get("updated") or 0
        for f in ("research.sqlite", "proposals.csv", "report.md"):
            p = os.path.join(d, f)
            if os.path.exists(p):
                stamp = max(stamp, os.path.getmtime(p))
        hit = self._detail_cache.get((kind, name))
        if hit and hit[0] == stamp:
            detail = hit[1]
        else:
            detail = _clean(runinfo.run_detail(kind, name, self.results_dir))
            self._detail_cache[(kind, name)] = (stamp, detail)
        log_name = "research.log" if kind == "research" else "band_search.log"
        lines = runinfo.tail(os.path.join(d, log_name), 30) or runinfo.tail(
            os.path.join(d, research_runs.CONSOLE_LOG), 30)
        ctx = self.ctx()
        with self.lock:
            v = (self.ledger.verifications.get(ctx.key) or {}).get("results", {})
            found = [{"id": pid, "label": e["label"],
                      "detail": next(s["detail"] for s in e["sources"]
                                     if s["kind"] == kind and s["run"] == name),
                      "weights": e["weights"], "verified": pid in v,
                      "metrics": v.get(pid)}
                     for pid, e in self.ledger.portfolios.items()
                     if any(s["kind"] == kind and s["run"] == name for s in e["sources"])]
        tickers = detail.get("tickers") or detail.get("config", {}).get("tickers") or ctx.tickers
        return {**detail, "log": lines, "ledger": _clean(found), "assets": asset_classes(tickers)}

    # ── actions ──────────────────────────────────────────────────────────
    def action(self, body: dict) -> dict:
        kind = body.get("type")
        if kind == "star":
            with self.lock:
                self.ledger.set_star(body["id"], bool(body.get("value", True)))
                self.ledger.save()
        elif kind == "note":
            with self.lock:
                self.ledger.set_note(body["id"], str(body.get("value", ""))[:2000])
                self.ledger.save()
        elif kind == "set_current":
            name = body.get("name") or None
            if name and name not in (self.library_get() or {}):
                raise ValueError(f"{name!r} non è nella libreria")
            with self.lock:
                self.ledger.current = name
                self.ledger.save()
        elif kind == "save_library":
            if not self.library_add:
                raise ValueError("Salvataggio in libreria non disponibile")
            name = str(body.get("name", "")).strip()
            if not name:
                raise ValueError("Serve un nome")
            with self.lock:
                w = dict(self.ledger.portfolios[body["id"]]["weights"])
            self.library_add(name, w)
        elif kind == "harvest":
            return {"ok": True, "counts": self.harvest()}
        elif kind == "verify":
            return {"ok": self.start_verify_thread()}
        elif kind == "stop_run":
            return {"ok": research_runs.stop_run(body["kind"], body["name"], self.results_dir)}
        else:
            raise ValueError(f"azione sconosciuta {kind!r}")
        self.bump()
        return {"ok": True}

    # ── router (pure, testable without sockets) ──────────────────────────
    def handle(self, method: str, path: str, query: dict, body: Optional[dict]) -> tuple[int, dict]:
        try:
            if method == "GET" and path == "/api/state":
                return 200, self.state()
            if method == "POST" and path == "/api/board":
                return 200, self.board(body or {})
            if method == "GET" and path == "/api/portfolio":
                return 200, self.portfolio(query["id"])
            if method == "GET" and path == "/api/run":
                return 200, self.run(query["kind"], query["name"])
            if method == "POST" and path == "/api/action":
                return 200, self.action(body or {})
            return 404, {"error": f"not found: {method} {path}"}
        except KeyError as e:
            return 404, {"error": f"non trovato: {e}"}
        except (ValueError, RuntimeError, FileNotFoundError) as e:
            return 400, {"error": str(e)}
        except Exception as e:  # noqa: BLE001 — reported to the page, logged here
            log.error("[RESEARCH] API %s %s failed", method, path, exc_info=True)
            return 500, {"error": str(e)}
