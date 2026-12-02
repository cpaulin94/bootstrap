"""The real portfolio (broker screenshot, 1 Dec 2026): risk now, distance and taxable sales to the
efficient targets from 7.75% up, and a greedy purchase order for new money (risk gradient).

Mapping to the engine's universe (approximations stated in the output):
  Vanguard EUR Eurozone Government Bond  -> GOVH (global govt EUR-hedged; similar role, Eurozone only)
  Amundi Prime Global Government Bond   -> GOVH
  Amundi Euro Government Bond 0-6M        -> cash, left out of the simulation (0.5%)
  WisdomTree Uranium and Nuclear Energy   -> not in the data, left out (1.2%)
  iMGP DBi Managed Futures                -> BTOP50 (the series is its proxy, data/README.md)
"""
import json, os, sys
import numpy as np

SCR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(SCR)
ROOT = os.path.abspath(os.path.join(OUT, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from engine.data import load_type_map, preload_returns
from engine.metrics import effective_n_sources
from engine.objective import EvalSpec, evaluate
from engine.worlds import build_worlds

# value EUR, unrealised P/L EUR, instrument kind (ETC gains/losses are "redditi diversi")
H = {
    "GOLD": [("iShares Physical Gold ETC", 15042.88, -3860.19, "ETC")],
    "EXUS": [("Xtrackers MSCI World ex USA", 5084.10, 840.33, "ETF")],
    "BTOP50": [("iMGP DBi Managed Futures", 4451.70, 88.14, "ETF")],
    "MWEQ": [("Invesco MSCI World Equal Weight", 23960.69, 3802.25, "ETF")],
    "HPRD": [("HSBC FTSE EPRA Nareit Developed", 22810.78, 1491.43, "ETF")],
    "GOVH": [("Vanguard EUR Eurozone Government Bond", 16822.26, -89.59, "ETF"),
             ("Amundi Prime Global Government Bond", 4232.31, -29.76, "ETF")],
    "IWMO": [("iShares Edge MSCI World Momentum", 34673.94, 2894.09, "ETF")],
    "XDWS": [("Xtrackers MSCI World Consumer Staples", 27737.97, 3490.41, "ETF")],
    "IWVL": [("iShares Edge MSCI World Value", 38500.00, 6670.68, "ETF")],
    "PRAM": [("Amundi Prime Emerging Markets", 27737.52, 4631.23, "ETF")],
}
OUTSIDE = {"cash 0-6M": (1150.83, 1.67), "uranio": (2715.93, -1212.57)}
TOTAL = 224920.90

M = json.load(open(os.path.join(OUT, "menu.json")))
t = M["tickers"]
val = np.array([sum(x[1] for x in H.get(k, [])) for k in t])
gain = np.array([sum(x[2] for x in H.get(k, [])) for k in t])
cur = val / val.sum()
cap = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in t])
_, R = preload_returns(t)
worlds = {w.name: w for w in build_worlds(R, t, 12, types=load_type_map(), include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
DIV = M["diversity"]
vol = R.std(axis=0) * np.sqrt(12)
Lsrc = np.array([next(m for m in DIV["measures"] if m["name"] == "fonti")["loadings"][x] for x in t], float) * vol[:, None]
Lreg = np.maximum(np.array([next(m for m in DIV["measures"] if m["name"] == "regimi")["loadings"][x] for x in t], float), 0)


def measure(W):
    W = np.atleast_2d(W)
    e = evaluate(W, [worlds["hist"]], spec, 12345, monthly=True)
    return e.ret_p50[0], e.ret_p1[0], effective_n_sources(W, Lsrc), effective_n_sources(W, Lreg)


p50, p1, ns, nr = measure(cur)
print(f"REALE (senza cash e uranio, {val.sum():,.0f} EUR): mediano {p50[0]:.2%}  p1 {p1[0]:+.2%}  fonti {ns[0]:.2f}  regimi {nr[0]:.2f}")
print("pesi:", ", ".join(f"{x} {w:.1%}" for x, w in sorted(zip(t, cur), key=lambda kv: -kv[1]) if w > 0))
print("rapporto plus/valore:", ", ".join(f"{x} {g / v:+.1%}" for x, g, v in zip(t, gain, val) if v > 0))

# ── targets from 7.75% up: sales needed, and the tax those sales trigger ───────
K = 112000 / val.sum()          # new money ~ half the portfolio (user, 25 Nov)
rows = [r for r in M["rows"] if not r.get("dominated_by") and r["ret_p50"] >= 0.0775 and r["kind"] != "oro5"]
print(f"\nBERSAGLI dal 7,75% (liquidità {K:.2f}x): vendite e tasse sulle plusvalenze (26%)")
for r in sorted(rows, key=lambda r: -r["ret_p1"]):
    w = np.array([r["weights"].get(x, 0) for x in t])
    sell = np.maximum(cur * val.sum() - w * val.sum() * (1 + K), 0)            # EUR sold per asset
    tax = float(np.sum(np.where(gain > 0, sell * gain / np.maximum(val, 1) * 0.26, 0)))
    minus = float(np.sum(np.where(gain < 0, sell * gain / np.maximum(val, 1), 0)))
    big = ", ".join(f"{x} {s / 1000:.0f}k" for x, s in sorted(zip(t, sell), key=lambda kv: -kv[1]) if s > 500)
    print(f"  {r['id']:8s} mediano {r['ret_p50']:.2%} p1 {r['ret_p1']:+.2%} fonti {r['n_src']:.1f} | vendi {sell.sum() / 1000:5.1f}k "
          f"tasse {tax:6.0f} minus {minus:6.0f} | {big}")

# ── marginal effect of 2k on each asset (the gradient at today's portfolio) ─────
print("\nGRADIENTE: +2.000 EUR su ciascun asset, dal portafoglio di oggi")
b0 = measure(cur)
cands = []
for j, x in enumerate(t):
    h = val.copy(); h[j] += 2000
    cands.append((x, h / h.sum()))
a, b, c, d = measure(np.array([w for _, w in cands]))
for i in np.argsort(-b):
    print(f"  {cands[i][0]:6s} p1 {100 * (b[i] - b0[1][0]):+.3f} punti  mediano {100 * (a[i] - b0[0][0]):+.3f}  fonti {c[i]:.2f}")

# ── greedy purchase order: 10k tranches, best p1 (+ the search's diversity tie-break) with median >= 7.75%
STEP, N = 5000.0, 23
hold = val.copy()
print(f"\nACQUISTI A TRANCHE da {STEP:,.0f} EUR (vincolo: mediano >= 7,75%, limiti oro 10%, trend 15%, altri 30%)")
seq = []
for k in range(N):
    cands = []
    for j, x in enumerate(t):
        h = hold.copy(); h[j] += STEP
        w = h / h.sum()
        if np.all(w <= cap + 1e-9):
            cands.append((x, w))
    W = np.array([w for _, w in cands])
    a, b, c, d = measure(W)
    score = b + 0.001 * (c - 1) + 0.002 * (d - 1)
    ok = a >= 0.0775
    i = int(np.argmax(np.where(ok, score, -np.inf))) if ok.any() else int(np.argmax(a))
    x = cands[i][0]
    hold[t.index(x)] += STEP
    seq.append(x)
    runner = sorted([(score[j], cands[j][0]) for j in range(len(cands)) if ok[j] and j != i], reverse=True)[:2]
    print(f"  {k + 1:2d}. +{STEP / 1000:.0f}k {x:6s} -> mediano {a[i]:.2%} p1 {b[i]:+.2%} fonti {c[i]:.2f} regimi {d[i]:.2f}"
          f"   (poi: {', '.join(r[1] for r in runner)})")
w = hold / hold.sum()
print("dopo:", ", ".join(f"{x} {v:.1%}" for x, v in sorted(zip(t, w), key=lambda kv: -kv[1]) if v > 0))
print("totale acquisti:", {x: seq.count(x) * STEP for x in dict.fromkeys(seq)})

# ── swaps from low-tax positions: sell 10k of A, buy 10k of the best B ─────────
print("\nSCAMBI da 10k (vendi A, compra il migliore B), partendo dal portafoglio DOPO gli acquisti")
base = measure(w)
for j, x in enumerate(t):
    if hold[j] < 10000:
        continue
    best = None
    for jj, y in enumerate(t):
        if jj == j:
            continue
        h = hold.copy(); h[j] -= 10000; h[jj] += 10000
        ww = h / h.sum()
        if np.any(ww > cap + 1e-9):
            continue
        a, b, c, d = measure(ww)
        if a[0] >= 0.0775 and (best is None or b[0] > best[1]):
            best = (y, b[0], a[0])
    g = gain[j] / val[j] if val[j] else 0
    tax = max(g, 0) * 10000 * 0.26
    if best:
        print(f"  vendi {x:6s} (plus {g:+.1%}, tasse {tax:4.0f}) -> compra {best[0]:6s}: p1 {best[1] - base[1][0]:+.2%} punti, mediano {best[2]:.2%}")
