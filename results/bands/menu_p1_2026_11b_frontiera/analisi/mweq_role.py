"""Does World Equal Weight (MWEQ) add anything to the portfolio?

1. Correlations of MWEQ's monthly EUR returns with the other holdings, and a regression of MWEQ on
   the other equity funds held (R2, residual volatility, alpha): how much of it is a copy.
2. Replacement test on the G1-2,5 target after 24 months (gold bought today, 7.9% floor): MWEQ's
   9.3% moved to each other holding, or spread pro rata over the other equity funds; full KPI set.
3. The same test on today's portfolio.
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

G = json.load(open(os.path.join(SCR, "variants_g1_gold.json")))
rows = {r["label"]: r for r in G["rows"]}
T = list(rows["oggi"]["weights"])
_, R = preload_returns(T)
ix = {t: i for i, t in enumerate(T)}

print(f"Dati: {R.shape[0]} mesi")
HELD = ['IWVL', 'IWMO', 'XDWS', 'PRAM', 'HPRD', 'EXUS', 'BTOP50', 'GOLD', 'GOVH']
print("Correlazione mensile di MWEQ con:", ", ".join(f"{t} {np.corrcoef(R[:, ix['MWEQ']], R[:, ix[t]])[0, 1]:.2f}" for t in HELD + ['WRDA']))
for name, X in [("Value+Momentum+Consumi+Emergenti+Immobiliare+World ex USA", ['IWVL', 'IWMO', 'XDWS', 'PRAM', 'HPRD', 'EXUS']),
                ("MSCI World", ['WRDA']), ("Value+Momentum+Consumi", ['IWVL', 'IWMO', 'XDWS'])]:
    A = np.column_stack([np.ones(len(R))] + [R[:, ix[t]] for t in X])
    y = R[:, ix['MWEQ']]
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ beta
    r2 = 1 - res.var() / y.var()
    print(f"  MWEQ ~ {name}: R2 {r2:.3f}, volatilità residua {res.std() * np.sqrt(12):.2%}/anno "
          f"(MWEQ {y.std() * np.sqrt(12):.2%}), alpha {beta[0] * 12:+.2%}/anno, pesi "
          + " ".join(f"{t} {b:+.2f}" for t, b in zip(X, beta[1:])))

worlds = {w.name: w for w in build_worlds(R, T, 12, types=load_type_map(), include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
rng = np.random.default_rng(99)
res = [World(f"h{b}", resample_history(R, rng, 24)) for b in range(100)]
D = {d["name"]: d for d in json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]}
vol = R.std(axis=0) * np.sqrt(12)
LS = np.array([D["fonti"]["loadings"][x] for x in T], float) * vol[:, None]
LG = np.array([D["fonti_geo"]["loadings"][x] for x in T], float) * vol[:, None]
EQ = ['IWVL', 'IWMO', 'XDWS', 'PRAM', 'HPRD', 'EXUS']

for base_label, title in [("oro 4500 24m", "G1-2,5 DOPO 24 MESI"), ("oggi", "OGGI")]:
    w0 = np.array([rows[base_label]["weights"][t] for t in T])
    m = w0[ix['MWEQ']]
    labels, W = ["con MWEQ"], [w0]
    w = w0.copy(); w[ix['MWEQ']] = 0
    eq = np.array([ix[t] for t in EQ]); w[eq] += m * w0[eq] / w0[eq].sum()
    labels.append("senza, pro quota sulle altre azioni"); W.append(w)
    for t in ['WRDA', 'IWVL', 'IWMO', 'XDWS', 'PRAM', 'EXUS', 'HPRD', 'GOVH']:
        w = w0.copy(); w[ix['MWEQ']] = 0; w[ix[t]] += m
        labels.append(f"senza, tutto in {t}"); W.append(w)
    W = np.array(W)
    fm = finalize(W, worlds, spec, 12345, res)
    s, gg = effective_n_sources(W, LS), effective_n_sources(W, LG)
    print(f"\n{title} (MWEQ {m:.1%}): mediano, p1 | medie neutre | storie alt. p1 tipica, 10% peggiori | fonti, geo")
    for i, l in enumerate(labels):
        r1 = fm.resampled_p1[:, i]
        print(f"  {l:38s} {fm.ret_p50[i]:.2%} {fm.ret_p1[i]:+.2%} | {fm.shrunk_p50[i]:.2%} {fm.shrunk_p1[i]:+.2%} | "
              f"{np.median(r1):+.2%} {np.percentile(r1, 10):+.2%} | {s[i]:.2f} {gg[i]:.2f}")
