"""Is it worth selling half of World Equal Weight (MWEQ) today, paying ~520 EUR of tax?

Strategies (all start from today's holdings, 2 Dec 2026, plus 2,000 EUR cash):
  A  G1-2,5 with gold: sell 2,500 World ex USA, buy 4,500 gold (sale + cash), then the greedy
     24-month plan (p1 + 0.02 * (geo sources - 1), median >= 7.9%).
  B  A + sell 12,000 MWEQ today in 2,000 steps, each into the asset the same score prefers; plan.
  P  A + sell 12,000 MWEQ today, proceeds spread pro rata over the other equity funds; plan.
Nothing sold today is bought back. After month 24 the 1,500 EUR/month go pro rata to each strategy's
own month-24 weights. Holdings are simulated in EUR month by month (buy and hold, no rebalancing),
with the average cost basis of every holding, on the SAME block-bootstrap paths for A, B and P
(common random numbers), in the historical and in the neutral-means (equal Sharpe) world.

At the end: wealth before tax (what heirs receive: inherited securities get a new tax basis) and
after selling everything (26% on each holding's gain; a holding at a loss pays nothing, its loss is
not offset against other holdings - ETF losses cannot offset ETF gains in Italy).
Also: the closed-form cost of paying tax t today instead of at the end, 0.74 * t * (g - 1), where g
is the growth factor of the money over the horizon.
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
ix = {t: i for i, t in enumerate(T)}
VAL = dict(GOLD=15006.92, EXUS=5112.45, BTOP50=4533.87, MWEQ=24146.64, HPRD=22903.73, GOVH=16763.96 + 4203.28,
           IWMO=35002.80, XDWS=27839.37, IWVL=38824.80, PRAM=27669.84)
GAIN = dict(GOLD=-3896.15, EXUS=868.68, BTOP50=170.31, MWEQ=3988.21, HPRD=1584.38, GOVH=0.0,   # bonds re-bought today
            IWMO=3222.95, XDWS=3591.81, IWVL=6995.48, PRAM=4563.55)
CAP = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in T])
FLOOR, LAM, MONTHLY, CASH, MWEQ_SALE = 0.079, 0.02, 1500.0, 2000.0, 12000.0
v0 = np.array([VAL.get(x, 0.0) for x in T])
basis0 = v0 - np.array([GAIN.get(x, 0.0) for x in T])

_, R = preload_returns(T)
worlds = {w.name: w for w in build_worlds(R, T, 12, types=load_type_map(), include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
D = {d["name"]: d for d in json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]}
vol = R.std(axis=0) * np.sqrt(12)
LG = np.array([D["fonti_geo"]["loadings"][x] for x in T], float) * vol[:, None]
LS = np.array([D["fonti"]["loadings"][x] for x in T], float) * vol[:, None]
LR = np.maximum(np.array([D["regimi"]["loadings"][x] for x in T], float), 0)


def best(H):
    W = H / H.sum(axis=1, keepdims=True)
    e = evaluate(W, [worlds["hist"]], spec, 12345, monthly=True)
    a, b = e.ret_p50[0], e.ret_p1[0]
    s = np.where(a >= FLOOR, b + LAM * (effective_n_sources(W, LG) - 1), -np.inf)
    return int(np.argmax(s)) if np.isfinite(s).any() else int(np.argmax(a))


def sell(h, basis, x, amount):
    """Sell `amount` of x at average cost: returns (cash after tax, tax)."""
    j = ix[x]
    gain = amount * (1 - basis[j] / h[j])
    tax = 0.26 * max(gain, 0.0)
    basis[j] *= 1 - amount / h[j]; h[j] -= amount
    return amount - tax, tax


def buy(h, basis, x, amount):
    h[ix[x]] += amount; basis[ix[x]] += amount


def plan(h, no_buy):
    h = h.copy(); months = []
    for _ in range(24):
        C = [(x, h + MONTHLY * np.eye(len(T))[j]) for j, x in enumerate(T) if x not in no_buy]
        C = [(x, hh) for x, hh in C if np.all(hh / hh.sum() <= CAP + 1e-9)]
        i = best(np.array([c[1] for c in C]))
        months.append(C[i][0]); h = C[i][1]
    return months, h / h.sum()


def strategy_A():
    h, b = v0.copy(), basis0.copy()
    cash, tax = sell(h, b, "EXUS", 2500)
    buy(h, b, "GOLD", cash + CASH)
    return h, b, tax, {"EXUS": 2500}, {"GOLD": cash + CASH}


S = {}
h, b, tax, sold, bought = strategy_A()
S["A"] = dict(h=h, b=b, tax=tax, sold=sold, bought=bought)
# B: MWEQ sold in 2,000 steps, each into the asset the score prefers
h, b, tax, sold, bought = strategy_A()
sold = dict(sold, MWEQ=MWEQ_SALE); bought = dict(bought)
for _ in range(int(MWEQ_SALE // 2000)):
    hh0, bb0 = h.copy(), b.copy()
    cash, t = sell(hh0, bb0, "MWEQ", 2000)
    C = [(y, hh0 + cash * np.eye(len(T))[ix[y]]) for y in T if y not in ("MWEQ", "EXUS")]
    C = [(y, hh) for y, hh in C if np.all(hh / hh.sum() <= CAP + 1e-9)]
    y = C[best(np.array([c[1] for c in C]))][0]
    cash, t = sell(h, b, "MWEQ", 2000); buy(h, b, y, cash); tax += t
    bought[y] = bought.get(y, 0) + cash
S["B"] = dict(h=h, b=b, tax=tax, sold=sold, bought=bought)
# P: pro rata over the other equity funds
h, b, tax, sold, bought = strategy_A()
cash, t = sell(h, b, "MWEQ", MWEQ_SALE); tax += t
EQ = ['IWVL', 'IWMO', 'XDWS', 'PRAM', 'HPRD']
share = h[[ix[x] for x in EQ]] / h[[ix[x] for x in EQ]].sum()
for x, s in zip(EQ, share):
    buy(h, b, x, cash * s); bought[x] = cash * s
S["P"] = dict(h=h, b=b, tax=tax, sold=dict(sold, MWEQ=MWEQ_SALE), bought=bought)

for k, s in S.items():
    s["months"], s["w24"] = plan(s["h"], set(s["sold"]))
    print(f"{k}: tasse oggi {s['tax']:.0f} | vendi {s['sold']} | compra {{{', '.join(f'{x}: {e:.0f}' for x, e in s['bought'].items())}}} | "
          + str({x: s['months'].count(x) * 1500 for x in dict.fromkeys(s['months'])}), flush=True)

# ── KPI table: today, after today, after 24 months ──────────────────────────
labels = ["oggi"] + [f"{k} {w}" for k in S for w in ("oggi", "24m")]
W = np.array([v0 / v0.sum()] + [x for s in S.values() for x in (s["h"] / s["h"].sum(), s["w24"])])
rng = np.random.default_rng(99)
res = [World(f"h{i}", resample_history(R, rng, 24)) for i in range(100)]
fm = finalize(W, worlds, spec, 12345, res)
src, geo, reg = (effective_n_sources(W, L) for L in (LS, LG, LR))
order = ['IWVL', 'IWMO', 'XDWS', 'PRAM', 'MWEQ', 'HPRD', 'EXUS', 'BTOP50', 'GOLD', 'GOVH', 'MVOL', 'WRDA']
kpi = []
for i, l in enumerate(labels):
    r1 = fm.resampled_p1[:, i]
    kpi.append(dict(label=l, p50=fm.ret_p50[i], p1=fm.ret_p1[i], n_p50=fm.shrunk_p50[i], n_p1=fm.shrunk_p1[i],
                    r_p1=float(np.median(r1)), r_p1_10=float(np.percentile(r1, 10)), fonti=src[i], geo=geo[i],
                    regimi=reg[i], weights={t: W[i][ix[t]] for t in order}))
    print(f"{l:8s} {fm.ret_p50[i]:.2%} {fm.ret_p1[i]:+.2%} | neutre {fm.shrunk_p50[i]:.2%} {fm.shrunk_p1[i]:+.2%} | storie "
          f"{np.median(r1):+.2%} {np.percentile(r1, 10):+.2%} | fonti {src[i]:.2f} geo {geo[i]:.2f} regimi {reg[i]:.2f} | "
          + " ".join(f"{t} {100 * W[i][ix[t]]:.1f}" for t in order if W[i][ix[t]] > 0.0005))


# ── euro simulation on common paths ─────────────────────────────────────────
def simulate(world, years, n_sim=20000, seed=2026):
    Rw = world.returns
    n_blocks = years
    starts = np.random.default_rng(seed).integers(0, Rw.shape[0] - 12 + 1, size=(n_sim, n_blocks))
    out = {}
    for k, s in S.items():
        h = np.tile(s["h"], (n_sim, 1)); b = np.tile(s["b"], (n_sim, 1))
        for m in range(years * 12):
            r = Rw[starts[:, m // 12] + m % 12]                   # (n_sim, A) this month's returns
            h *= 1 + r
            if m < 24:
                j = ix[s["months"][m]]; h[:, j] += MONTHLY; b[:, j] += MONTHLY
            else:
                h += MONTHLY * s["w24"]; b += MONTHLY * s["w24"]
        pre = h.sum(axis=1)
        post = pre - 0.26 * np.maximum(h - b, 0).sum(axis=1)
        out[k] = (pre, post)
    return out


summary = {}
for wname in ("hist", "shrunk"):
    for years in (10, 20):
        sim = simulate(worlds[wname], years)
        print(f"\n=== mondo {wname}, {years} anni (ricchezza finale in EUR, stessi scenari) ===")
        for kind, idx in (("prima delle tasse (eredità)", 0), ("dopo aver venduto tutto", 1)):
            a = sim["A"][idx]
            order_a = np.argsort(a)
            print(f"  {kind}: A mediana {np.median(a):,.0f}, A 1% peggiore {np.percentile(a, 1):,.0f}")
            for k in ("B", "P"):
                d = sim[k][idx] - a
                rows = {"media": d.mean(), "mediana": np.median(d), "P(meglio)": (d > 0).mean()}
                for q, name in ((0.01, "peggior 1% di A"), (0.05, "peggior 5% di A"), (0.10, "peggior 10% di A")):
                    rows[name] = d[order_a[: int(q * len(a))]].mean()
                rows["miglior 10% di A"] = d[order_a[-int(0.1 * len(a)):]].mean()
                x = sim[k][idx]
                rows["1% peggiore: diff"] = np.percentile(x, 1) - np.percentile(a, 1)
                rows["mediana: diff"] = np.median(x) - np.median(a)
                summary[f"{wname}|{years}|{idx}|{k}"] = {q: float(v) for q, v in rows.items()}
                print(f"    {k}-A: " + ", ".join(f"{q} {v:+,.0f}" if q != "P(meglio)" else f"{q} {v:.0%}" for q, v in rows.items()))

print("\nCosto del pagare t oggi invece che alla fine (t = 520 EUR): 0.74 * t * (g - 1), in EUR finali")
for r in (0.04, 0.06, 0.08):
    print(f"  rendimento {r:.0%}: " + ", ".join(f"{n} anni {0.74 * 520 * ((1 + r) ** n - 1):,.0f}" for n in (10, 20, 30)))
json.dump(dict(strategies={k: dict(tax=s["tax"], sold=s["sold"], bought=s["bought"], months=s["months"],
                                    w24=dict(zip(T, s["w24"].tolist()))) for k, s in S.items()},
               kpi=[{k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()} for r in kpi],
               euro=summary), open(os.path.join(SCR, "mweq_sale.json"), "w"), indent=1)
