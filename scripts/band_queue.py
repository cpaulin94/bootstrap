"""Run several band searches one after the other from a terminal, with a short progress line.

    uv run scripts/band_queue.py results/bands/menu_p1_2026_11_queue.json
    uv run scripts/band_queue.py QUEUE.json --workers 6       # faster, busier Mac
    uv run scripts/band_queue.py QUEUE.json --only acquisti   # one run of the queue

QUEUE.json: {"runs": [{"name": "<run name>", "args": ["--risk", "p1", ...]}, ...]}
("--name" is added from "name"; "--workers" from the command line.)

Built to leave the Mac usable:
- runs go one at a time, each with --workers worker processes (default 4 = the
  performance cores of an M-series chip; each worker is one band);
- every process runs at low priority (nice 10), and numpy/BLAS is pinned to one
  thread per worker, so the workers are the only parallelism;
- `caffeinate` keeps the Mac awake while the queue runs (screen can still sleep).

A run already completed (status "completata" + proposals.csv) is skipped; pass
--force to redo it. Ctrl-C stops the current run cleanly (band_search marks it
interrupted) and the rest of the queue. Logs: results/bands/<name>/band_search.log
and stdout.txt.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANDS_DIR = os.path.join(ROOT, "results", "bands")
THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
               "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS")


def read_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def mins(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600}h{sec % 3600 // 60:02d}" if sec >= 3600 else f"{sec // 60}m{sec % 60:02d}"


def progress_line(name: str, out_dir: str, t0: float) -> str:
    st = read_json(os.path.join(out_dir, "status.json"))
    found = []
    try:
        with open(os.path.join(out_dir, "progress.jsonl"), encoding="utf-8") as f:
            found = [json.loads(x) for x in f if x.strip()]
    except (OSError, ValueError):
        pass
    total = st.get("proposals_total")
    parts = [time.strftime("%H:%M"), name, mins(time.time() - t0)]
    if total:
        parts.append(f"proposte {len(found)}/{total}")
    if st.get("bands_total"):
        parts.append(f"fasce chiuse {st.get('bands_done') or 0}/{st['bands_total']}")
    if found:
        last = found[-1]
        lo = round(last["band"][0] * 200) / 2               # searched band edges carry the level offset
        comma = lambda x, d: f"{x:.{d}f}".replace(".", ",")
        parts.append(f"ultima trovata: fascia {comma(lo, 1)}% n° {last['rank']} "
                     f"(mediano {comma(last['ret_p50'] * 100, 2)}%)")
    if st.get("status"):
        parts.append(st["status"])
    return " · ".join(parts)


def run_one(name: str, args: list[str], workers: int, nice: int, every: float) -> bool:
    """Run one band search to the end; True if it completed."""
    out_dir = os.path.join(BANDS_DIR, name)
    os.makedirs(out_dir, exist_ok=True)
    for stale in ("status.json", "progress.jsonl"):           # a previous, interrupted attempt
        if os.path.exists(os.path.join(out_dir, stale)):
            os.remove(os.path.join(out_dir, stale))
    cmd = [sys.executable, os.path.join(ROOT, "scripts", "band_search.py"), *args,
           "--name", name, "--workers", str(workers)]
    env = dict(os.environ, **{v: "1" for v in THREAD_VARS})
    log = open(os.path.join(out_dir, "stdout.txt"), "w", encoding="utf-8")
    t0 = time.time()
    print(f"\n▶ {name}: {workers} processi, priorità bassa (nice {nice})", flush=True)
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL, preexec_fn=lambda: os.nice(nice))
    next_at = t0 + min(every, 10)                          # first line soon, then every `every` s
    try:
        while proc.poll() is None:
            time.sleep(1)
            if time.time() >= next_at:
                print("  " + progress_line(name, out_dir, t0), flush=True)
                next_at += every
    except KeyboardInterrupt:
        # Ctrl-C reached band_search too (same process group): let it write its status
        print(f"\n■ interruzione: aspetto che {name} chiuda...", flush=True)
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.send_signal(signal.SIGTERM)
        raise
    finally:
        log.close()
    st = read_json(os.path.join(out_dir, "status.json"))
    ok = proc.returncode == 0 and st.get("status") == "completata"
    if ok:
        print(f"✓ {name} completata in {mins(time.time() - t0)} → {os.path.relpath(out_dir, ROOT)}/report.md",
              flush=True)
    else:
        print(f"✗ {name} terminata con codice {proc.returncode} dopo {mins(time.time() - t0)}; "
              f"vedi {os.path.relpath(out_dir, ROOT)}/stdout.txt", flush=True)
        with open(os.path.join(out_dir, "stdout.txt"), encoding="utf-8") as f:
            print("  " + "  ".join(f.readlines()[-5:]), flush=True)
    return ok


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("queue")
    p.add_argument("--workers", type=int, default=4, help="processes per run (default 4)")
    p.add_argument("--nice", type=int, default=10, help="scheduling priority, 0-19 (higher = gentler)")
    p.add_argument("--every", type=float, default=30, help="seconds between progress lines")
    p.add_argument("--only", nargs="*", default=None, help="run only these names from the queue")
    p.add_argument("--force", action="store_true", help="redo runs already completed")
    a = p.parse_args(argv)

    runs = read_json(a.queue).get("runs", [])
    if a.only:
        runs = [r for r in runs if r["name"] in a.only or r["name"].split("_")[-1] in a.only]
    if not runs:
        print("Nessuna ricerca da fare: controlla il file di coda e --only.")
        return 1
    todo = []
    for r in runs:
        d = os.path.join(BANDS_DIR, r["name"])
        st = read_json(os.path.join(d, "status.json"))
        if st.get("state") == "running" and st.get("pid"):
            try:
                os.kill(int(st["pid"]), 0)
                print(f"! {r['name']} risulta già in esecuzione (pid {st['pid']}): la salto.")
                continue
            except OSError:
                pass                                   # stale status from a dead process
        if not a.force and st.get("status") == "completata" and os.path.exists(os.path.join(d, "proposals.csv")):
            print(f"= {r['name']} già completata: la salto (--force per rifarla).")
            continue
        todo.append(r)
    print(f"Coda: {', '.join(r['name'] for r in todo) or 'niente'} · {a.workers} processi per ricerca · "
          f"una ricerca alla volta · Ctrl-C per fermare.")
    if shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    t0 = time.time()
    try:
        for r in todo:
            run_one(r["name"], r["args"], a.workers, a.nice, a.every)
    except KeyboardInterrupt:
        print("Coda fermata.")
        return 130
    print(f"\nFatto in {mins(time.time() - t0)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
