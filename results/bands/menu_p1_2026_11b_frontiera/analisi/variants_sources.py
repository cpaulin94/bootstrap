"""Ladder of variants with more effective return sources (personal portfolio, 1,500 EUR/month).

Each variant: (1) today, the bond funds are merged into GOVH, then `sell` EUR are moved out of equity
holdings in 2,500 EUR swaps, each swap the one that most raises the score (taxes reported); (2) 24 monthly
purchases of 1,500 EUR, each into the asset that most raises the score. Score = p1 + lam * (sources - 1),
subject to median >= floor. lam = 0 is plain risk minimisation (variant A of the previous plan).
"""
import json, os, sys
import numpy as np

SCR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from engine.data import load_type_map, preload_returns
from engine.metrics import effective_n_sources
from engine.objective import EvalSpec, evaluate
from engine.worlds import build_worlds

T = ['BTOP50', 'EXUS', 'GOLD', 'GOVH', 'HPRD', 'IWMO', 'IWVL', 'LGAP', 'MVOL', 'MWEQ', 'PRAM', 'SP5A', 'WEBN', 'WRDA', 'XDWS']
NAME = dict(GOLD="Oro", EXUS="World ex USA", BTOP50="Trend (DBi)", MWEQ="World Equal Weight", HPRD="Immobiliare",
            GOVH="Titoli di Stato (GOVH)", IWMO="Momentum", XDWS="Consumi di base", IWVL="Value", PRAM="Emergenti",
            SP5A="S&P 500", LGAP="Pacifico ex Giappone", MVOL="Min volatility", WEBN="All-World", WRDA="MSCI World")
VAL = dict(GOLD=15042.88, EXUS=5084.10, BTOP50=4451.70, MWEQ=23960.69, HPRD=22810.78, GOVH=16822.26 + 4232.31,
           IWMO=34673.94, XDWS=27737.97, IWVL=38500.00, PRAM=27737.52)
GAIN = dict(GOLD=-3860.19, EXUS=840.33, BTOP50=88.14, MWEQ=3802.25, HPRD=1491.43, GOVH=-119.35,
            IWMO=2894.09, XDWS=3490.41, IWVL=6670.68, PRAM=4631.23)
SELLABLE = ("HPRD", "IWMO", "XDWS", "MWEQ", "PRAM", "EXUS", "IWVL")   # equity holdings with gains
CAP = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in T])
MEASURE = sys.argv[1] if len(sys.argv) > 1 else "fonti"          # or "fonti_geo"
MAX_SELL = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0     # max share of a holding sold today
TAG = sys.argv[3] if len(sys.argv) > 3 else ""
NO_REBUY = len(sys.argv) > 4 and sys.argv[4] == "norebuy"
VARIANTS = [  # (label, lam, EUR sold today, median floor)
    ("A", 0.000, 0, 0.0775),
    ("D1", 0.010, 0, 0.0775),
    ("D2", 0.020, 5000, 0.0775),
    ("D3", 0.040, 10000, 0.0775),
    ("D4", 0.080, 20000, 0.0775),
    ("D5", 0.150, 30000, 0.0760),
]
if len(sys.argv) > 1:   # geography-aware ladder
    VARIANTS = [("A", 0.0, 0, 0.0775), ("G1", 0.02, 10000, 0.0775), ("G2", 0.04, 20000, 0.0775),
                ("G3", 0.08, 30000, 0.0775), ("G4", 0.15, 30000, 0.0760), ("G5", 0.15, 45000, 0.0760)]

_, R = preload_returns(T)
hist = build_worlds(R, T, 12, types=load_type_map(), include=("hist",))[0]
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
D = json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]
vol = R.std(axis=0) * np.sqrt(12)
_M = {d["name"]: d for d in D}
LS = np.array([_M[MEASURE]["loadings"][x] for x in T], float) * vol[:, None]
LS0 = np.array([_M["fonti"]["loadings"][x] for x in T], float) * vol[:, None]
LR = np.maximum(np.array([_M["regimi"]["loadings"][x] for x in T], float), 0)
v = np.array([VAL.get(x, 0.0) for x in T]); g = np.array([GAIN.get(x, 0.0) for x in T])


def meas(H):
    W = np.atleast_2d(H) / np.atleast_2d(H).sum(axis=1, keepdims=True)
    e = evaluate(W, [hist], spec, 12345, monthly=True)
    return e.ret_p50[0], e.ret_p1[0], effective_n_sources(W, LS), effective_n_sources(W, LR)


def pick(cands, lam, floor):
    H = np.array([c[1] for c in cands])
    a, b, s, r = meas(H)
    score = np.where(a >= floor, b + lam * (s - 1), -np.inf)
    i = int(np.argmax(score)) if np.isfinite(score).any() else int(np.argmax(a))
    return cands[i], a[i], b[i], s[i], r[i]


def fmt(x):
    return f"{x:,.0f}".replace(",", ".")


out = []
a0, b0, s0, r0 = meas(v)
for label, lam, sell, floor in VARIANTS:
    h = v.copy(); sold, bought, tax = {}, {}, 0.0
    for _ in range(int(sell // 2500)):                     # today's swaps, 2,500 EUR each
        cands = []
        for x in SELLABLE:
            j = T.index(x)
            if NO_REBUY and x in bought:
                continue
            if h[j] < 2500 + 1 or sold.get(x, 0) + 2500 > MAX_SELL * v[j] + 1e-6:
                continue
            for jj, y in enumerate(T):
                if y == x or (NO_REBUY and y in sold):
                    continue
                hh = h.copy(); hh[j] -= 2500; hh[jj] += 2500
                if np.all(hh / hh.sum() <= CAP + 1e-9):
                    cands.append(((x, y), hh))
        ((x, y), h), *_ = pick(cands, lam, floor)
        sold[x] = sold.get(x, 0) + 2500; bought[y] = bought.get(y, 0) + 2500
        tax += max(g[T.index(x)], 0) / v[T.index(x)] * 2500 * 0.26
    a1, b1, s1, r1 = meas(h)
    months = []
    for _ in range(24):
        cands = []
        for j, x in enumerate(T):
            if NO_REBUY and x in sold:          # never pay tax on a sale and buy the same thing back
                continue
            hh = h.copy(); hh[j] += 1500
            if np.all(hh / hh.sum() <= CAP + 1e-9):
                cands.append((x, hh))
        (x, h), *_ = pick(cands, lam, floor)
        months.append(x)
    a2, b2, s2, r2 = meas(h)
    out.append(dict(label=label, lam=lam, floor=floor, sold=sold, bought=bought, tax=tax, months=months,
                    w0=(v / v.sum()).tolist(), w2=(h / h.sum()).tolist(),
                    m0=[a0[0], b0[0], s0[0], r0[0]], m1=[a1[0], b1[0], s1[0], r1[0]], m2=[a2[0], b2[0], s2[0], r2[0]]))
    print(f"{label}: oggi vendi {sold} compra {bought} tasse {tax:.0f} | dopo op. med {a1[0]:.2%} p1 {b1[0]:+.2%} fonti {s1[0]:.2f} "
          f"| 24 mesi med {a2[0]:.2%} p1 {b2[0]:+.2%} fonti {s2[0]:.2f} regimi {r2[0]:.2f} | acquisti "
          + str({x: months.count(x) * 1500 for x in dict.fromkeys(months)}))
json.dump(dict(tickers=T, names=NAME, measure=MEASURE, max_sell=MAX_SELL, variants=out),
          open(os.path.join(SCR, f"variants_sources{TAG}.json"), "w"), indent=1)
