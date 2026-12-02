"""Every KPI of the G1 variants at three moments: today, after today's trades, after 24 months.

Reads variants_sources_g1.json (variants_g1.py). The portfolio after today's trades is rebuilt from
`sold` / `bought` the way variants_g1.py does it (each sale's tax is taken out of what it buys).
KPIs: historical median and p1, the same under neutral means (equal Sharpe), p1 across 100 resampled
histories (median and 10% worst), effective return sources (old and geographic) and regimes.
"""
import json, os, sys
import numpy as np
SCR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from engine.bands import finalize
from engine.data import load_type_map, preload_returns
from engine.metrics import effective_n_sources
from engine.objective import EvalSpec
from engine.worlds import World, build_worlds, resample_history

TAG = sys.argv[1] if len(sys.argv) > 1 else ""
V = json.load(open(os.path.join(SCR, f"variants_sources_g1{TAG}.json")))
T = V["tickers"]
VAL = dict(GOLD=15006.92, EXUS=5112.45, BTOP50=4533.87, MWEQ=24146.64, HPRD=22903.73, GOVH=16763.96 + 4203.28,
           IWMO=35002.80, XDWS=27839.37, IWVL=38824.80, PRAM=27669.84)
GAIN = dict(EXUS=868.68, MWEQ=3988.21, HPRD=1584.38, IWMO=3222.95, XDWS=3591.81, IWVL=6995.48, PRAM=4563.55)
v = np.array([VAL.get(x, 0.0) for x in T])
SHOW = ("G1-0", "G1-2.5", "G1-5", "G1")

labels, W = ["oggi"], [v / v.sum()]
for x in V["variants"]:
    if x["label"] not in SHOW:
        continue
    h = v.copy()
    tax = {k: GAIN[k] / VAL[k] * s * 0.26 for k, s in x["sold"].items()}
    for k, s in x["sold"].items():
        h[T.index(k)] -= s
    nb = sum(x["bought"].values())
    for k, b in x["bought"].items():
        h[T.index(k)] += b - sum(tax.values()) * b / nb
    labels += [f"{x['label']} oggi", f"{x['label']} 24m"]
    W += [np.array(x["w1"]) if "w1" in x else h / h.sum(), np.array(x["w2"])]
W = np.array(W)

_, R = preload_returns(T)
worlds = {w.name: w for w in build_worlds(R, T, 12, types=load_type_map(), include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
rng = np.random.default_rng(99)
res = [World(f"h{b}", resample_history(R, rng, 24)) for b in range(100)]
fm = finalize(W, worlds, spec, 12345, res)
D = {d["name"]: d for d in json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]}
vol = R.std(axis=0) * np.sqrt(12)
src = effective_n_sources(W, np.array([D["fonti"]["loadings"][x] for x in T], float) * vol[:, None])
geo = effective_n_sources(W, np.array([D["fonti_geo"]["loadings"][x] for x in T], float) * vol[:, None])
reg = effective_n_sources(W, np.maximum(np.array([D["regimi"]["loadings"][x] for x in T], float), 0))
out = []
for i, l in enumerate(labels):
    r1 = fm.resampled_p1[:, i]
    row = dict(label=l, p50=fm.ret_p50[i], p1=fm.ret_p1[i], n_p50=fm.shrunk_p50[i], n_p1=fm.shrunk_p1[i],
               r_p1=float(np.median(r1)), r_p1_10=float(np.percentile(r1, 10)),
               fonti=src[i], geo=geo[i], regimi=reg[i], weights=dict(zip(T, W[i].tolist())))
    out.append({k: (float(x) if isinstance(x, (float, np.floating)) else x) for k, x in row.items()})
    print(f"{l:12s} {row['p50']:.2%} {row['p1']:+.2%} | neutre {row['n_p50']:.2%} {row['n_p1']:+.2%} | "
          f"storie {row['r_p1']:+.2%} {row['r_p1_10']:+.2%} | fonti {src[i]:.2f} geo {geo[i]:.2f} regimi {reg[i]:.2f}")
json.dump(out, open(os.path.join(SCR, f"variants_stages_g1{TAG}.json"), "w"), indent=1)
