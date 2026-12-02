"""bootstrap_gui.research_runs — launching and stopping research / band runs.

Runs are separate PROCESSES (``scripts/research.py``, ``scripts/band_search.py``),
not threads of the GUI: they last hours, use every core through their own
``multiprocessing.Pool``, and must survive the GUI being closed. They are
started in their own session, so closing the window does not kill them,
and the Research panel re-attaches to them through the ``status.json``
heartbeat they write (:mod:`engine.runinfo`). Stopping one sends SIGINT to
its process group: the same thing as Ctrl-C in a terminal, so the script
writes its final report before exiting.
"""

from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Optional

from engine import config as cfg
from engine.runinfo import read_status, run_state

SCRIPTS = {
    "research": os.path.join(cfg.BASE_DIR, "scripts", "research.py"),
    "bands": os.path.join(cfg.BASE_DIR, "scripts", "band_search.py"),
}
CONSOLE_LOG = "console.log"
_NAME_RE = re.compile(r"^[\w.\-]{1,64}$")


@dataclass
class RunRequest:
    """Everything the panel can set. Fields a kind does not use are ignored."""
    kind: str = "research"
    name: str = "ricerca"
    caps: dict[str, float] = field(default_factory=dict)
    drop: list[str] = field(default_factory=list)
    current: Optional[str] = None
    seed: int = 0
    keep_awake: bool = True
    # research
    hours: float = 8.0
    date_start: Optional[str] = None
    date_end: Optional[str] = None
    gammas: list[float] = field(default_factory=lambda: [2.0, 3.0, 5.0])
    worlds: list[str] = field(default_factory=lambda: ["hist", "shrunk", "views", "regime"])
    views: dict[str, float] = field(default_factory=lambda: {"GOLD": 0.1})
    aggregate: str = "min"
    dd_limit: Optional[float] = None
    n_sim: int = 2000
    n_sim_final: int = 8000
    population: int = 1500
    generations: int = 12
    tolerance: float = 0.001
    converge_tol: float = 0.005
    min_iters: int = 60
    fresh: bool = False
    # bands
    band_min: float = 0.06
    band_max: float = 0.09
    band_step: float = 0.005
    per_band: int = 6
    min_turnover: float = 0.30
    risk: str = "max_dd"
    band_n_sim: int = 50_000
    resampled: int = 100


def build_command(req: RunRequest) -> list[str]:
    """argv for the run (without the optional ``caffeinate`` wrapper)."""
    if req.kind not in SCRIPTS:
        raise ValueError(f"unknown run kind {req.kind!r}")
    if not _NAME_RE.match(req.name):
        raise ValueError("Il nome può contenere solo lettere, cifre, '_', '-' e '.' (max 64)")
    a = [sys.executable, SCRIPTS[req.kind], "--name", req.name, "--seed", str(req.seed)]
    for t, v in sorted(req.caps.items()):
        a += ["--cap", f"{t}={v:g}"]
    if req.drop:
        a += ["--drop", *req.drop]
    if req.current:
        a += ["--current", req.current]
    if req.kind == "research":
        a += ["--hours", f"{req.hours:g}", "--gammas", *[f"{g:g}" for g in req.gammas],
              "--worlds", *req.worlds, "--aggregate", req.aggregate,
              "--n-sim", str(req.n_sim), "--n-sim-final", str(req.n_sim_final),
              "--population", str(req.population), "--generations", str(req.generations),
              "--tolerance", f"{req.tolerance:g}", "--converge-tol", f"{req.converge_tol:g}",
              "--min-iters", str(req.min_iters)]
        for t, v in sorted(req.views.items()):
            a += ["--view", f"{t}={v:g}"]
        if req.date_start:
            a += ["--date-start", req.date_start]
        if req.date_end:
            a += ["--date-end", req.date_end]
        if req.dd_limit is not None:
            a += ["--dd-limit", f"{req.dd_limit:g}"]
        if req.fresh:
            a.append("--fresh")
    else:
        a += ["--band-min", f"{req.band_min:g}", "--band-max", f"{req.band_max:g}",
              "--band-step", f"{req.band_step:g}", "--per-band", str(req.per_band),
              "--min-turnover", f"{req.min_turnover:g}", "--risk", req.risk,
              "--n-sim", str(req.band_n_sim), "--n-sim-final", str(req.band_n_sim),
              "--resampled", str(req.resampled)]
    return a


def run_dir(kind: str, name: str, results_dir: str = cfg.RESULTS_DIR) -> str:
    return os.path.join(results_dir, kind, name)


def start_run(req: RunRequest, results_dir: str = cfg.RESULTS_DIR) -> subprocess.Popen:
    """Start the run detached from the GUI. stdout/stderr go to
    ``console.log`` in the run directory (tracebacks included)."""
    d = run_dir(req.kind, req.name, results_dir)
    if run_state(d) == "running":
        raise RuntimeError(f"La run {req.name!r} è già in corso")
    argv = build_command(req)
    if req.keep_awake and sys.platform == "darwin" and shutil.which("caffeinate"):
        argv = ["caffeinate", "-i", *argv]
    os.makedirs(d, exist_ok=True)
    log = open(os.path.join(d, CONSOLE_LOG), "ab")
    try:
        return subprocess.Popen(argv, cwd=cfg.BASE_DIR, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=True)
    finally:
        log.close()


def stop_run(kind: str, name: str, results_dir: str = cfg.RESULTS_DIR) -> bool:
    """Ctrl-C the run (its whole process group). False if it was not running."""
    d = run_dir(kind, name, results_dir)
    if run_state(d) != "running":
        return False
    pid = int(read_status(d)["pid"])
    try:
        os.killpg(os.getpgid(pid), signal.SIGINT)
    except (ProcessLookupError, PermissionError):
        return False
    return True


_APPEND_ARGS = {"cap", "view"}                    # argparse action="append"
_SKIP_ARGS = {"workers_resolved", "fresh", "report_only", "no_early_stop"}


def resume_command(name: str, results_dir: str = cfg.RESULTS_DIR) -> list[str]:
    """argv that resumes research run *name* with the arguments it was last
    started with (stored by the script in its SQLite ``meta``). Resuming
    needs identical settings, which the script itself enforces."""
    import json
    import sqlite3

    db = os.path.join(run_dir("research", name, results_dir), "research.sqlite")
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as con:
        row = con.execute("SELECT value FROM meta WHERE key='args'").fetchone()
    if not row:
        raise RuntimeError("Questa run è stata avviata prima che gli argomenti venissero salvati: "
                           "riprendila dal terminale con gli stessi parametri.")
    args = json.loads(row[0])
    argv = [sys.executable, SCRIPTS["research"]]
    for k, v in args.items():
        if k in _SKIP_ARGS or v is None or v is False or v == []:
            continue
        flag = "--" + k.replace("_", "-")
        if v is True:
            argv.append(flag)
        elif k in _APPEND_ARGS:
            for x in v:
                argv += [flag, str(x)]
        elif isinstance(v, list):
            argv += [flag, *[str(x) for x in v]]
        else:
            argv += [flag, str(v)]
    return argv


def resume_run(name: str, *, hours: Optional[float] = None, keep_awake: bool = True,
               results_dir: str = cfg.RESULTS_DIR) -> subprocess.Popen:
    d = run_dir("research", name, results_dir)
    if run_state(d) == "running":
        raise RuntimeError(f"La run {name!r} è già in corso")
    argv = resume_command(name, results_dir)
    if hours is not None:
        i = argv.index("--hours")
        argv[i + 1] = f"{hours:g}"
    if keep_awake and sys.platform == "darwin" and shutil.which("caffeinate"):
        argv = ["caffeinate", "-i", *argv]
    log = open(os.path.join(d, CONSOLE_LOG), "ab")
    try:
        return subprocess.Popen(argv, cwd=cfg.BASE_DIR, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=True)
    finally:
        log.close()


def parse_assignments(text: str) -> dict[str, float]:
    """``"GOLD=0.15, BTOP50=15%"`` -> ``{"GOLD": 0.15, "BTOP50": 0.15}``.
    A value with ``%`` (or above 1) is read as a percentage."""
    out: dict[str, float] = {}
    for part in re.split(r"[,\s;]+", text.strip()):
        if not part:
            continue
        k, sep, v = part.partition("=")
        if not sep or not k.strip() or not v.strip():
            raise ValueError(f"'{part}': usa la forma TICKER=valore")
        pct = v.strip().endswith("%")
        x = float(v.strip().rstrip("%").replace(",", "."))
        out[k.strip().upper()] = x / 100 if pct or x > 1 else x
    return out


def parse_numbers(text: str) -> list[float]:
    """``"2 3 5"`` or ``"2, 3, 5"`` -> ``[2.0, 3.0, 5.0]`` (decimals with '.')."""
    vals = [float(x) for x in re.split(r"[\s;,]+", text.strip()) if x]
    if not vals:
        raise ValueError("serve almeno un valore")
    return vals
