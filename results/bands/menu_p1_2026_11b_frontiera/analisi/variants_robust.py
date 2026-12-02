"""Overfitting check of the source ladder: neutral means (equal Sharpe) and 100 resampled histories."""
import json, os, sys
import numpy as np
SCR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from engine.bands import finalize
from engine.data import load_type_map, preload_returns
from engine.objective import EvalSpec
from engine.worlds import World, build_worlds, resample_history
from engine.metrics import effective_n_sources
TAG = sys.argv[1] if len(sys.argv) > 1 else ""
V = json.load(open(os.path.join(SCR, f"variants_sources{TAG}.json")))
T = V["tickers"]
_, R = preload_returns(T)
worlds = {w.name: w for w in build_worlds(R, T, 12, types=load_type_map(), include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
rng = np.random.default_rng(99)
res = [World(f"h{b}", resample_history(R, rng, 24)) for b in range(100)]
W = np.array([V["variants"][0]["w0"]] + [x["w2"] for x in V["variants"]])
fm = finalize(W, worlds, spec, 12345, res)
DD = {d["name"]: d for d in json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]}
vol = R.std(axis=0) * np.sqrt(12)
ns = {k: effective_n_sources(W, np.array([DD[k]["loadings"][x] for x in T], float) * vol[:, None]) for k in ("fonti", "fonti_geo")}
labels = ["oggi"] + [x["label"] for x in V["variants"]]
print("var   med   p1    | medie neutre: med  p1  (calo med) | storie alt.: p1 mediana, p1 10% peggiori, p50 10–90")
for i, l in enumerate(labels):
    rp, r1 = fm.resampled_p50[:, i], fm.resampled_p1[:, i]
    print(f"{l:5s} {fm.ret_p50[i]:.2%} {fm.ret_p1[i]:+.2%} | {fm.shrunk_p50[i]:.2%} {fm.shrunk_p1[i]:+.2%} ({(fm.shrunk_p50[i]-fm.ret_p50[i])*100:+.2f}) "
          f"| {np.median(r1):+.2%} {np.percentile(r1, 10):+.2%} | {np.percentile(rp, 10):.2%}–{np.percentile(rp, 90):.2%} | fonti {ns['fonti'][i]:.2f} geo {ns['fonti_geo'][i]:.2f}")
