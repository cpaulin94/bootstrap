"""G1-2,5 with part of today's 4,500 EUR (2,500 from selling World ex USA + 2,000 cash) put in gold.

Today's trades are fixed by hand (gold share in GOLD_TODAY); then the same 24 monthly purchases as
variants_g1.py (greedy, p1 + 0.02 * (geo sources - 1), median >= 7.9%, World ex USA not bought back).
Every portfolio (after today, after 24 months) gets the full KPI set of variants_stages.py.
"""
import json, os, sys
import numpy as np
SCR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from engine.bands import finalize
from engine.data import load_type_map, preload_returns
from engine.metrics import effective_n_sources
from engine.objective import EvalSpec, evaluate
from engine.worlds import World, build_worlds, resample_history

T = ['BTOP50', 'EXUS', 'GOLD', 'GOVH', 'HPRD', 'IWMO', 'IWVL', 'LGAP', 'MVOL', 'MWEQ', 'PRAM', 'SP5A', 'WEBN', 'WRDA', 'XDWS']
VAL = dict(GOLD=15006.92, EXUS=5112.45, BTOP50=4533.87, MWEQ=24146.64, HPRD=22903.73, GOVH=16763.96 + 4203.28,
           IWMO=35002.80, XDWS=27839.37, IWVL=38824.80, PRAM=27669.84)
TAX = 868.68 / 5112.45 * 2500 * 0.26
CAP = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in T])
FLOOR, LAM = 0.079, 0.02
GOLD_TODAY = (0, 1500, 2500, 4500)          # EUR of today's 4,500 that go to gold; the rest to DBi
v = np.array([VAL.get(x, 0.0) for x in T])

_, R = preload_returns(T)
worlds = {w.name: w for w in build_worlds(R, T, 12, types=load_type_map(), include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
D = {d["name"]: d for d in json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]}
vol = R.std(axis=0) * np.sqrt(12)
LG = np.array([D["fonti_geo"]["loadings"][x] for x in T], float) * vol[:, None]
LS = np.array([D["fonti"]["loadings"][x] for x in T], float) * vol[:, None]
LR = np.maximum(np.array([D["regimi"]["loadings"][x] for x in T], float), 0)


def pick(H):
    W = H / H.sum(axis=1, keepdims=True)
    e = evaluate(W, [worlds["hist"]], spec, 12345, monthly=True)
    a, b = e.ret_p50[0], e.ret_p1[0]
    score = np.where(a >= FLOOR, b + LAM * (effective_n_sources(W, LG) - 1), -np.inf)
    return int(np.argmax(score)) if np.isfinite(score).any() else int(np.argmax(a))


labels, W, plans = ["oggi"], [v / v.sum()], {}
for gold in GOLD_TODAY:
    h = v.copy()
    h[T.index("EXUS")] -= 2500
    h[T.index("GOLD")] += gold
    h[T.index("BTOP50")] += 4500 - gold - TAX
    w1 = h / h.sum()
    months = []
    for _ in range(24):
        C = [(x, h + 1500 * np.eye(len(T))[j]) for j, x in enumerate(T) if x != "EXUS"]
        C = [(x, hh) for x, hh in C if np.all(hh / hh.sum() <= CAP + 1e-9)]
        i = pick(np.array([c[1] for c in C]))
        months.append(C[i][0]); h = C[i][1]
    plans[gold] = months
    labels += [f"oro {gold} oggi", f"oro {gold} 24m"]
    W += [w1, h / h.sum()]
W = np.array(W)
rng = np.random.default_rng(99)
res = [World(f"h{b}", resample_history(R, rng, 24)) for b in range(100)]
fm = finalize(W, worlds, spec, 12345, res)
src, geo, reg = (effective_n_sources(W, L) for L in (LS, LG, LR))
order = ['IWVL', 'IWMO', 'XDWS', 'PRAM', 'MWEQ', 'HPRD', 'EXUS', 'BTOP50', 'GOLD', 'GOVH']
out = []
for i, l in enumerate(labels):
    r1 = fm.resampled_p1[:, i]
    out.append(dict(label=l, p50=float(fm.ret_p50[i]), p1=float(fm.ret_p1[i]), n_p50=float(fm.shrunk_p50[i]),
                    n_p1=float(fm.shrunk_p1[i]), r_p1=float(np.median(r1)), r_p1_10=float(np.percentile(r1, 10)),
                    fonti=float(src[i]), geo=float(geo[i]), regimi=float(reg[i]), weights=dict(zip(T, W[i].tolist()))))
    print(f"{l:14s} {fm.ret_p50[i]:.2%} {fm.ret_p1[i]:+.2%} | neutre {fm.shrunk_p50[i]:.2%} {fm.shrunk_p1[i]:+.2%} | "
          f"storie {np.median(r1):+.2%} {np.percentile(r1, 10):+.2%} | fonti {src[i]:.2f} geo {geo[i]:.2f} regimi {reg[i]:.2f} | "
          + " ".join(f"{100 * W[i][T.index(t)]:.1f}" for t in order))
for g, m in plans.items():
    s = {}
    for k, x in enumerate(m, 1):
        s.setdefault(x, []).append(k)
    print(g, {x: (ks, 1500 * len(ks)) for x, ks in s.items()})
json.dump(dict(rows=out, plans={str(k): m for k, m in plans.items()}), open(os.path.join(SCR, "variants_g1_gold.json"), "w"), indent=1)
