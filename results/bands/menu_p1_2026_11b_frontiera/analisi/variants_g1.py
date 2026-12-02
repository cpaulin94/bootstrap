"""Variants of G1 with fewer sales today (personal portfolio, broker screenshot of 2 Dec 2026).

Same mechanics as variants_sources.py (fonti_geo measure, at most half of any position sold, nothing
sold today is bought back): bond funds merged into GOVH, then `sell` EUR swapped in 2,500 EUR steps,
then 24 monthly purchases of 1,500 EUR, each step the one that most raises p1 + lam * (sources - 1)
with median >= floor. The tax on each sale (26% of the gain share) is taken out of the amount bought.
`sellers` restricts which holdings may be sold (None = any equity holding with a gain).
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
# 2 Dec 2026; money market (1,150.65, blocked) and uranium (2,749.55) kept outside
VAL = dict(GOLD=15006.92, EXUS=5112.45, BTOP50=4533.87, MWEQ=24146.64, HPRD=22903.73, GOVH=16763.96 + 4203.28,
           IWMO=35002.80, XDWS=27839.37, IWVL=38824.80, PRAM=27669.84)
GAIN = dict(GOLD=-3896.15, EXUS=868.68, BTOP50=170.31, MWEQ=3988.21, HPRD=1584.38, GOVH=-147.89 - 58.79,
            IWMO=3222.95, XDWS=3591.81, IWVL=6995.48, PRAM=4563.55)
EQUITY = ("HPRD", "IWMO", "XDWS", "MWEQ", "PRAM", "EXUS", "IWVL")
LOWTAX = ("HPRD", "IWMO")                 # gain under 10% of value
CAP = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in T])
STEP, MONTHLY, MONTHS, MAX_SELL = 2500.0, 1500.0, 24, 0.5
FLOOR = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0775     # median floor; with an argument only
TAG = sys.argv[2] if len(sys.argv) > 2 else ""                   # the four main variants are run
CASH = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0          # new money invested today, 1,000 EUR steps
VARIANTS = [  # label, lam, EUR sold today, median floor, sellers
    ("G1", 0.02, 10000, 0.0775, EQUITY),
    ("G1-7.5", 0.02, 7500, 0.0775, EQUITY),
    ("G1-5", 0.02, 5000, 0.0775, EQUITY),
    ("G1-2.5", 0.02, 2500, 0.0775, EQUITY),
    ("G1-0", 0.02, 0, 0.0775, EQUITY),
    ("G1-0+", 0.04, 0, 0.0775, EQUITY),
    ("G1-5T", 0.02, 5000, 0.0775, LOWTAX),
    ("G1-10T", 0.02, 10000, 0.0775, LOWTAX),
]
if len(sys.argv) > 1:
    VARIANTS = [(l, lam, sell, FLOOR, who) for l, lam, sell, _, who in VARIANTS if l in ("G1", "G1-5", "G1-2.5", "G1-0")]

_, R = preload_returns(T)
hist = build_worlds(R, T, 12, types=load_type_map(), include=("hist",))[0]
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
D = {d["name"]: d for d in json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]}
vol = R.std(axis=0) * np.sqrt(12)
LS = np.array([D["fonti_geo"]["loadings"][x] for x in T], float) * vol[:, None]
LS0 = np.array([D["fonti"]["loadings"][x] for x in T], float) * vol[:, None]
v = np.array([VAL.get(x, 0.0) for x in T]); g = np.array([GAIN.get(x, 0.0) for x in T])


def meas(H):
    W = np.atleast_2d(H) / np.atleast_2d(H).sum(axis=1, keepdims=True)
    e = evaluate(W, [hist], spec, 12345, monthly=True)
    return e.ret_p50[0], e.ret_p1[0], effective_n_sources(W, LS), effective_n_sources(W, LS0)


def pick(cands, lam, floor):
    a, b, s, _ = meas(np.array([c[1] for c in cands]))
    score = np.where(a >= floor, b + lam * (s - 1), -np.inf)
    return cands[int(np.argmax(score)) if np.isfinite(score).any() else int(np.argmax(a))]


def snap(h):
    a, b, s, s0 = meas(h)
    return [float(a[0]), float(b[0]), float(s[0]), float(s0[0])]


out = []
m0 = snap(v)
print(f"OGGI {v.sum():,.0f} EUR: med {m0[0]:.2%} p1 {m0[1]:+.2%} geo {m0[2]:.2f} fonti {m0[3]:.2f}", flush=True)
for label, lam, sell, floor, sellers in VARIANTS:
    h = v.copy(); sold, bought, tax = {}, {}, 0.0
    for _ in range(int(sell // STEP)):
        cands = []
        for x in sellers:
            j = T.index(x)
            if x in bought or sold.get(x, 0) + STEP > MAX_SELL * v[j] + 1e-6:
                continue
            t = max(g[j], 0) / v[j] * STEP * 0.26
            for jj, y in enumerate(T):
                if y == x or y in sold:
                    continue
                hh = h.copy(); hh[j] -= STEP; hh[jj] += STEP - t
                if np.all(hh / hh.sum() <= CAP + 1e-9):
                    cands.append(((x, y, t), hh))
        (x, y, t), h = pick(cands, lam, floor)
        sold[x] = sold.get(x, 0) + STEP; bought[y] = bought.get(y, 0) + STEP; tax += t
    cash_to = {}
    for _ in range(int(CASH // 1000)):
        cands = []
        for j, x in enumerate(T):
            if x in sold:
                continue
            hh = h.copy(); hh[j] += 1000
            if np.all(hh / hh.sum() <= CAP + 1e-9):
                cands.append((x, hh))
        x, h = pick(cands, lam, floor)
        cash_to[x] = cash_to.get(x, 0) + 1000
    w1 = (h / h.sum()).tolist()
    m1 = snap(h)
    months, m12 = [], None
    for k in range(MONTHS):
        cands = []
        for j, x in enumerate(T):
            if x in sold:
                continue
            hh = h.copy(); hh[j] += MONTHLY
            if np.all(hh / hh.sum() <= CAP + 1e-9):
                cands.append((x, hh))
        x, h = pick(cands, lam, floor)
        months.append(x)
        if k == 11:
            m12 = snap(h)
    m2 = snap(h)
    out.append(dict(label=label, lam=lam, floor=floor, sellers=list(sellers), sold=sold, bought=bought, tax=tax, cash=CASH, cash_to=cash_to, w1=w1,
                    months=months, w0=(v / v.sum()).tolist(), w2=(h / h.sum()).tolist(), m0=m0, m1=m1, m12=m12, m2=m2))
    print(f"{label:7s} vendi {sum(sold.values()):6.0f} tasse {tax:4.0f} {sold} -> {bought} liquidità {cash_to} | oggi {m1[0]:.2%} {m1[1]:+.2%} "
          f"| 12m {m12[0]:.2%} {m12[1]:+.2%} | 24m {m2[0]:.2%} {m2[1]:+.2%} geo {m2[2]:.2f} fonti {m2[3]:.2f} | "
          + str({x: months.count(x) * 1500 for x in dict.fromkeys(months)}), flush=True)
json.dump(dict(tickers=T, names=NAME, measure="fonti_geo", max_sell=MAX_SELL, variants=out),
          open(os.path.join(SCR, f"variants_sources_g1{TAG}.json"), "w"), indent=1)
