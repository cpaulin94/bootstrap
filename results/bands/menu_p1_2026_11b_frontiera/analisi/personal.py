"""Personal portfolio (broker screenshot, 1 Dec 2026), no big injection: 1,500 EUR/month.

1. Today, tax-neutral: the positions close to break-even (govt bonds, DBi trend, money market)
   form a pool that can be re-spent freely; every other holding stays as it is. Search the pool's
   best allocation (max p1 with median >= a floor). Random search on the pool, screened at 10k
   paths, finalists re-measured at 50k on the menu's final seed.
2. Then monthly 1,500 EUR, greedy: each month into the asset that raises p1 most, median >= floor.
3. Small taxable trims: what selling part of a low-gain holding (REITs +6.5%) would add.
"""
import os, sys
import numpy as np

SCR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from engine.data import load_type_map, preload_returns
from engine.objective import EvalSpec, evaluate
from engine.worlds import build_worlds

T = ['BTOP50', 'EXUS', 'GOLD', 'GOVH', 'HPRD', 'IWMO', 'IWVL', 'LGAP', 'MVOL', 'MWEQ', 'PRAM', 'SP5A', 'WEBN', 'WRDA', 'XDWS']
# EUR value and unrealised P/L; both govt bond funds -> GOVH; money market and uranium kept outside
VAL = dict(GOLD=15042.88, EXUS=5084.10, BTOP50=4451.70, MWEQ=23960.69, HPRD=22810.78, GOVH=16822.26 + 4232.31,
           IWMO=34673.94, XDWS=27737.97, IWVL=38500.00, PRAM=27737.52)
GAIN = dict(GOLD=-3860.19, EXUS=840.33, BTOP50=88.14, MWEQ=3802.25, HPRD=1491.43, GOVH=-89.59 - 29.76,
            IWMO=2894.09, XDWS=3490.41, IWVL=6670.68, PRAM=4631.23)
CASH = 1150.83                              # money market: VAT/tax money of the user's business, NOT available
POOL_FROM = ("GOVH", "BTOP50")             # near break-even: sold into the pool today
MONTHLY, MONTHS = 1500.0, 24
FLOORS = (0.0775, 0.0785, 0.0795)
CAP = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in T])

_, R = preload_returns(T)
hist = build_worlds(R, T, 12, types=load_type_map(), include=("hist",))[0]
fin = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
scr = EvalSpec(gammas=(3.0,), n_sim=10000, horizon_years=10, block=12)
v = np.array([VAL.get(x, 0.0) for x in T])
g = np.array([GAIN.get(x, 0.0) for x in T])


def m(W, spec=fin):
    e = evaluate(np.atleast_2d(W), [hist], spec, 12345, monthly=spec is fin)
    return e.ret_p50[0], e.ret_p1[0]


def show(h, label):
    a, b = m(h / h.sum())
    print(f"{label}: mediano {a[0]:.2%}  p1 {b[0]:+.2%} | " + ", ".join(
        f"{x} {w:.1%}" for x, w in sorted(zip(T, h / h.sum()), key=lambda kv: -kv[1]) if w > 0.001))
    return a[0], b[0]


print(f"Portafoglio nel modello: {v.sum():,.0f} EUR (fuori: monetario {CASH:,.0f}, uranio 2,716)")
show(v, "OGGI")

# ── 1. tax-neutral pool ─────────────────────────────────────────────────────
fixed = v.copy()
pool = 0.0
for x in POOL_FROM:
    pool += fixed[T.index(x)]
    fixed[T.index(x)] = 0.0
print(f"\nBlocco riallocabile senza tasse: {pool:,.0f} EUR (titoli di Stato e DBi; il monetario è bloccato)")
rng = np.random.default_rng(7)
targets = ["GOVH", "BTOP50", "GOLD", "XDWS", "SP5A", "IWMO", "LGAP", "MVOL", "IWVL", "PRAM", "EXUS"]
idx = [T.index(x) for x in targets]
N = 3000
A = np.zeros((N, len(T)))
for i in range(N):                                    # sparse random splits of the pool
    k = rng.integers(1, 5)
    pick = rng.choice(len(idx), size=k, replace=False)
    share = rng.dirichlet(np.ones(k))
    A[i, [idx[p] for p in pick]] = share
A[:len(idx)] = np.eye(len(T))[idx]                   # pure single-asset choices too
H = fixed[None, :] + A * pool
W = H / H.sum(axis=1, keepdims=True)
ok = np.all(W <= CAP + 1e-9, axis=1)
W, H = W[ok], H[ok]
a, b = m(W, scr)
best_today = {}
for fl in FLOORS:
    good = np.where(a >= fl)[0]
    top = good[np.argsort(-b[good])[:40]]
    a2, b2 = m(W[top])
    keep = a2 >= fl
    j = top[keep][np.argmax(b2[keep])] if keep.any() else None
    if j is None:
        print(f"  mediano >= {fl:.2%}: nessuna allocazione del blocco ci arriva")
        continue
    alloc = {x: (H[j][T.index(x)] - fixed[T.index(x)]) for x in T if H[j][T.index(x)] - fixed[T.index(x)] > 1}
    best_today[fl] = H[j]
    a3, b3 = m(W[j])
    print(f"  mediano >= {fl:.2%}: compra " + ", ".join(f"{x} {e:,.0f}" for x, e in sorted(alloc.items(), key=lambda kv: -kv[1]))
          + f"  -> mediano {a3[0]:.2%} p1 {b3[0]:+.2%}")

# named variants of the pool: what the user intends vs what the model prefers
gov = v[T.index("GOVH")]; dbi = v[T.index("BTOP50")]
VARIANTS = {"Stato tutto in GOVH (come oggi)": {"GOVH": gov, "BTOP50": dbi},
            "metà Stato in trend": {"GOVH": gov / 2, "BTOP50": dbi + gov / 2},
            "niente Stato: trend e oro": None}
for name, alloc in list(VARIANTS.items()):
    if alloc is None:
        VARIANTS[name] = best_today[FLOORS[0]]
    else:
        h = fixed.copy()
        for x, e in alloc.items():
            h[T.index(x)] += e
        VARIANTS[name] = h
print()
for name, h in VARIANTS.items():
    show(h, f"VARIANTE {name}")
best_today = {FLOORS[0]: None}

# ── 2. monthly purchases ────────────────────────────────────────────────────
for name, h0 in VARIANTS.items():
    fl = FLOORS[0]
    h = h0.copy()
    buys = {}
    for k in range(MONTHS):
        C = []
        for j, x in enumerate(T):
            hh = h.copy(); hh[j] += MONTHLY
            ww = hh / hh.sum()
            if np.all(ww <= CAP + 1e-9):
                C.append((x, hh))
        aa, bb = m(np.array([c[1] / c[1].sum() for c in C]))
        okk = aa >= fl
        i = int(np.argmax(np.where(okk, bb, -np.inf))) if okk.any() else int(np.argmax(aa))
        h = C[i][1]
        buys[C[i][0]] = buys.get(C[i][0], 0) + MONTHLY
        if k in (11, 23):
            print(f"\n  [{name}] dopo {k + 1} mesi di 1.500 EUR, acquisti: "
                  + ", ".join(f"{x} {e:,.0f}" for x, e in sorted(buys.items(), key=lambda kv: -kv[1])))
            show(h, f"  [{name}] dopo {k + 1} mesi")

# ── 3. small taxable trims on top of the 7.75% plan of today ───────────────
print("\nVendite piccole con plusvalenza (dalla variante con lo Stato tutto in GOVH):")
h0 = VARIANTS["Stato tutto in GOVH (come oggi)"]
base = m(h0 / h0.sum())
for x in ("HPRD", "MWEQ", "IWMO"):
    j = T.index(x)
    for amt in (5000.0, 10000.0):
        best = None
        for y in T:
            if y == x:
                continue
            hh = h0.copy(); hh[j] -= amt; hh[T.index(y)] += amt
            ww = hh / hh.sum()
            if np.any(ww > CAP + 1e-9):
                continue
            aa, bb = m(ww)
            if aa[0] >= FLOORS[0] and (best is None or bb[0] > best[1]):
                best = (y, bb[0], aa[0])
        tax = max(g[j], 0) / v[j] * amt * 0.26
        print(f"  vendi {amt:,.0f} di {x} (tasse ~{tax:,.0f} EUR) -> compra {best[0]}: p1 {100 * (best[1] - base[1][0]):+.2f} punti, mediano {best[2]:.2%}")
