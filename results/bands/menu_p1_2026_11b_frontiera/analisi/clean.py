"""Simplified versions of the shortlisted portfolios: drop positions under 3%, re-spread the weight
without breaking the caps, round to whole percent, re-measure on the same draws. Writes
../shortlist_clean.json. Buy-only portfolios also keep their buy-only floors."""
import json, os, sys
import numpy as np

SCR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(SCR)
ROOT = os.path.abspath(os.path.join(OUT, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from engine.bands import buy_only_floor
from engine.data import load_type_map, preload_returns
from engine.objective import EvalSpec, evaluate
from engine.worlds import build_worlds

M = json.load(open(os.path.join(OUT, "menu.json")))
J = json.load(open(os.path.join(SCR, "judgements.json")))
t = M["tickers"]
rows = {r["id"]: r for r in M["rows"]}
cap = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in t])
cur = np.array([M["current"]["weights"].get(x, 0.0) for x in t])
_, R = preload_returns(t)
worlds = {w.name: w for w in build_worlds(R, t, 12, types=load_type_map(), include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)


def clean(w, floor, thr=0.03):
    s = np.where(w >= thr, w, 0.0)
    s = np.maximum(s, floor)
    for _ in range(50):          # renormalise to 1 without breaking caps or floors
        s = np.clip(s, floor, cap)
        free = 1 - s.sum()
        if abs(free) < 1e-12:
            break
        room = (s > 0) & ((s < cap - 1e-12) if free > 0 else (s > floor + 1e-12))
        s[room] += free * s[room] / s[room].sum()
    p = np.ceil(floor * 100 - 1e-9)                       # whole percent, never under a floor
    p = np.maximum(p, np.floor(s * 100 + 1e-9))
    rem = int(round(100 - p.sum()))
    for j in np.argsort(-(s * 100 - p)):
        if rem <= 0:
            break
        if p[j] > 0 and p[j] + 1 <= cap[j] * 100 + 1e-9:
            p[j] += 1
            rem -= 1
    lo_int = np.ceil(floor * 100 - 1e-9)
    for j in np.argsort(s * 100 - p):                     # rounding up to floors can overshoot 100
        if rem >= 0:
            break
        if p[j] - 1 >= max(lo_int[j], 1):
            p[j] -= 1
            rem += 1
    assert rem == 0, (w, p)
    return p / 100


def clean_buys(w, k):
    """Buy-only portfolios: keep what is held, drop purchases under 0.5 EUR per 100 of portfolio,
    spread their money over the other purchases, round purchases to 0.5 EUR. No sale by construction."""
    room = lambda b: cap * (1 + k) - cur - b              # purchase room left under each cap
    b = np.maximum(w * (1 + k) - cur, 0.0)
    b = np.where(b >= 0.005, b, 0.0)
    for _ in range(50):                                   # re-spend the dropped crumbs, never over a cap
        gap = k - b.sum()
        open_ = (b > 0) & (room(b) > 1e-12)
        if gap < 1e-12 or not open_.any():
            break
        b[open_] += np.minimum(gap * b[open_] / b[open_].sum(), room(b)[open_])
    b = np.floor(b * 200 + 1e-9) / 200                    # whole half-euros per 100 of portfolio
    for j in np.argsort(-b):                              # rounding remainder where a cap leaves room
        add = min(k - b.sum(), max(room(b)[j], 0.0))
        if b[j] > 0 and add > 0:
            b[j] += add
    assert abs(b.sum() - k) < 1e-9, b
    return (cur + b) / (1 + k)


def measure(W):
    e = evaluate(W, [worlds["hist"]], spec, 12345, monthly=True)
    es = evaluate(W, [worlds["shrunk"]], spec, 12346)
    return e, es


out = {}
for pid in J["shortlist"] + J.get("shortlist_buy", []):
    r = rows[pid]
    w = np.array([r["weights"].get(x, 0) for x in t])
    w = w / w.sum()
    if r["kind"] == "acquisti":
        floor = buy_only_floor(cur, M["injection"])
        cands = [clean_buys(w, M["injection"])]
    else:
        # drop positions under 3%; if that moves the portfolio (the freed weight can only go where
        # caps leave room), drop only those under 2%, then 1%
        floor = np.zeros(len(t))
        cands = [clean(w, floor, thr) for thr in (0.03, 0.02, 0.01)]
    for s in cands:
        assert abs(s.sum() - 1) < 1e-9 and np.all(s <= cap + 1e-9) and np.all(s >= floor - 1e-9), (pid, s)
    e, es = measure(np.vstack([w] + cands))
    ok = [j for j in range(1, len(cands) + 1)
          if abs(e.ret_p50[0, j] - e.ret_p50[0, 0]) <= 0.0015 and e.ret_p1[0, j] - e.ret_p1[0, 0] >= -0.002]
    j = ok[0] if ok else 1
    s = cands[j - 1]
    e.ret_p50[0, 1], e.ret_p1[0, 1], e.max_dd[0, 1], es.ret_p50[0, 1] = (
        e.ret_p50[0, j], e.ret_p1[0, j], e.max_dd[0, j], es.ret_p50[0, j])
    if r["kind"] == "acquisti":                           # what to buy, EUR per 100 of current portfolio
        buys = {x: round(float(v) * 100, 2) for x, v in zip(t, s * (1 + M["injection"]) - cur) if v > 1e-9}
    else:
        buys = None
    out[pid] = dict(weights={x: float(v) for x, v in zip(t, s) if v > 0}, buys=buys, ret_p50=float(e.ret_p50[0, 1]),
                    ret_p1=float(e.ret_p1[0, 1]), max_dd=float(e.max_dd[0, 1]), shrunk_p50=float(es.ret_p50[0, 1]))
    print(pid, "orig", f"{e.ret_p50[0, 0]:.4f} {e.ret_p1[0, 0]:+.4f}", "| clean",
          f"{e.ret_p50[0, 1]:.4f} {e.ret_p1[0, 1]:+.4f} {e.max_dd[0, 1]:.3f}",
          ", ".join(f"{x} {v:.0%}" for x, v in sorted(out[pid]["weights"].items(), key=lambda kv: -kv[1])))
json.dump(out, open(os.path.join(OUT, "shortlist_clean.json"), "w"), indent=1)
