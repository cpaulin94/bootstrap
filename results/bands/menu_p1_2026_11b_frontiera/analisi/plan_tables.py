"""Exact plan per variant: today -> trades now -> month-by-month purchases -> final weights."""
import os, sys
import numpy as np
SCR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SCR, "..", "..", "..", ".."))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from engine.data import load_type_map, preload_returns
from engine.objective import EvalSpec, evaluate
from engine.worlds import build_worlds
from engine.metrics import effective_n_sources, effective_n_types
import json

T = ['BTOP50', 'EXUS', 'GOLD', 'GOVH', 'HPRD', 'IWMO', 'IWVL', 'LGAP', 'MVOL', 'MWEQ', 'PRAM', 'SP5A', 'WEBN', 'WRDA', 'XDWS']
NAME = dict(GOLD="Oro (iShares Physical Gold)", EXUS="World ex USA (Xtrackers)", BTOP50="Trend (iMGP DBi)",
            MWEQ="World Equal Weight (Invesco)", HPRD="Immobiliare (HSBC EPRA Nareit)", GOVH="Titoli di Stato (GOVH)",
            IWMO="Momentum (iShares)", XDWS="Consumi di base (Xtrackers)", IWVL="Value (iShares)",
            PRAM="Emergenti (Amundi)", SP5A="S&P 500", LGAP="Pacifico ex Giappone", MVOL="Min volatility")
VAL = dict(GOLD=15042.88, EXUS=5084.10, BTOP50=4451.70, MWEQ=23960.69, HPRD=22810.78, GOVH=16822.26 + 4232.31,
           IWMO=34673.94, XDWS=27737.97, IWVL=38500.00, PRAM=27737.52)
CAP = np.array([0.10 if x == "GOLD" else (0.15 if x == "BTOP50" else 0.30) for x in T])
_, R = preload_returns(T)
hist = build_worlds(R, T, 12, types=load_type_map(), include=("hist",))[0]
spec = EvalSpec(gammas=(3.0,), n_sim=50000, horizon_years=10, block=12)
m = lambda W: (lambda e: (e.ret_p50[0], e.ret_p1[0]))(evaluate(np.atleast_2d(W), [hist], spec, 12345, monthly=True))
v = np.array([VAL.get(x, 0.0) for x in T])
_D = json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))["measures"]
_vol = R.std(axis=0) * np.sqrt(12)
LS = np.array([_D[0]["loadings"][x] for x in T], float) * _vol[:, None]
LR = np.maximum(np.array([_D[1]["loadings"][x] for x in T], float), 0)
div = lambda h: (float(effective_n_sources(h / h.sum(), LS)[0]), float(effective_n_sources(h / h.sum(), LR)[0]),
                 float(effective_n_types(h / h.sum(), T)))
DIVSUM = []
gov, dbi = VAL["GOVH"], VAL["BTOP50"]
VARIANTS = {
 "A · Titoli di Stato tutti in GOVH": [],
 "B · Come A, più 5.000 € di immobiliare in oro": [("HPRD", -5000), ("GOLD", +5000)],
 "C · Metà dei titoli di Stato nel trend": [("GOVH", -gov / 2), ("BTOP50", +gov / 2)],
}
for name, trades in VARIANTS.items():
    h = v.copy()
    for x, e in trades:
        h[T.index(x)] += e
    a0, b0 = m(v / v.sum()); a1, b1 = m(h / h.sum()); d0, d1 = div(v), div(h)
    months = []
    for k in range(24):
        C = []
        for j, x in enumerate(T):
            hh = h.copy(); hh[j] += 1500
            if np.all(hh / hh.sum() <= CAP + 1e-9):
                C.append((x, hh))
        aa, bb = m(np.array([c[1] / c[1].sum() for c in C]))
        ok = aa >= 0.0775
        i = int(np.argmax(np.where(ok, bb, -np.inf))) if ok.any() else int(np.argmax(aa))
        h = C[i][1]; months.append(C[i][0])
    a2, b2 = m(h / h.sum()); d2 = div(h)
    DIVSUM.append((name, d0, d1, d2))
    print(f"\n### {name}\n")
    print("Operazioni oggi: vendi Vanguard EUR Eurozone Gov (16.822 €) e Amundi Global Gov (4.232 €), compra GOVH 21.054 €"
          + "".join(f"; {'vendi' if e < 0 else 'compra'} {abs(e):,.0f} € di {NAME[x]}".replace(",", ".") for x, e in trades) + ".")
    # schedule as runs
    runs, start = [], 0
    for k in range(1, 25):
        if k == 24 or months[k] != months[start]:
            runs.append((start + 1, k, months[start])); start = k
    print("\nCalendario (1.500 € al mese, tutti nello stesso ETF quel mese):\n")
    print("| Mesi | Compra |\n|---|---|")
    for s_, e_, x in runs:
        print(f"| {s_}{'' if s_ == e_ else '–' + str(e_)} | {NAME[x]} |")
    buys = {x: months.count(x) * 1500 for x in dict.fromkeys(months)}
    print("\n| ETF | Oggi | Operazioni oggi | Acquisti in 24 mesi | Dopo 24 mesi |\n|---|---|---|---|---|")
    w0, w2 = v / v.sum(), h / h.sum()
    tr = dict(trades)
    for j in np.argsort(-w2):
        x = T[j]
        if w0[j] == 0 and w2[j] == 0:
            continue
        t_ = tr.get(x, 0)
        print(f"| {NAME[x]} | {w0[j] * 100:.1f}% | {'' if not t_ else ('+' if t_ > 0 else '−') + f'{abs(t_):,.0f} €'.replace(',', '.')} | "
              f"{'' if x not in buys else f'{buys[x]:,.0f} €'.replace(',', '.')} | {w2[j] * 100:.1f}% |".replace(".0%", ",0%").replace(".", ",", 0))
    print(f"| **Rendimento mediano / caso 1% peggiore** | {a0[0] * 100:.2f}% / {b0[0] * 100:+.2f}% | dopo le operazioni: {a1[0] * 100:.2f}% / {b1[0] * 100:+.2f}% | | {a2[0] * 100:.2f}% / {b2[0] * 100:+.2f}% |")

print("\nDIVERSIFICAZIONE (fonti effettive su 8 / regimi coperti su 4 / classi alla vecchia maniera)")
for name, d0, d1, d2 in DIVSUM:
    print(name, "| oggi", [round(x, 2) for x in d0], "| dopo operazioni", [round(x, 2) for x in d1], "| dopo 24 mesi", [round(x, 2) for x in d2])
