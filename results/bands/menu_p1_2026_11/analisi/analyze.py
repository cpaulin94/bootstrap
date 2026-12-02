"""Menu analysis: re-measure the current portfolio with the band run's exact seeds,
historical stress windows, fundamentals-based quality score. Writes menu.json."""
import json, os, sys
import numpy as np, pandas as pd

ROOT = "/Users/cpaulin94/Desktop/Personale/source_pers/bootstrap"
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from engine.bands import finalize
from engine.data import _load_and_filter, align_on_common_dates, load_type_map, preload_returns
from engine.metrics import effective_n_types
from engine.objective import EvalSpec
from engine.worlds import World, build_worlds, resample_history

RUN = sys.argv[1] if len(sys.argv) > 1 else "menu_p1_2026_11"
OUT = os.path.join(ROOT, "results", "bands", RUN)
cfgj = json.load(open(os.path.join(OUT, "config.json")))
tickers = cfgj["tickers"]
props = pd.read_csv(os.path.join(OUT, "proposals.csv"))
W = props[tickers].to_numpy(float)
W = W / W.sum(axis=1, keepdims=True)

lib = json.load(open(".portfolio_library.json"))
cur = np.array([float(lib["real_love_corr"].get(t, 0.0)) for t in tickers]); cur /= cur.sum()

# ── current portfolio, same final seed / worlds / resampled histories as the run
_, R = preload_returns(tickers)
_, months = align_on_common_dates({t: _load_and_filter(t, True, None, None) for t in tickers}, tickers)
seed = cfgj["seed"]
worlds = {w.name: w for w in build_worlds(R, tickers, cfgj["block"], types=load_type_map(),
                                          include=("hist", "shrunk"))}
spec = EvalSpec(gammas=(3.0,), n_sim=cfgj["n_sim_final"], horizon_years=cfgj["horizon"], block=cfgj["block"])
rng = np.random.default_rng(seed + 99)
res = [World(f"h{b}", resample_history(R, rng, cfgj["history_block"])) for b in range(cfgj["resampled"])]
fm = finalize(cur[None], worlds, spec, seed + 12345, res)
current = dict(ret_p50=float(fm.ret_p50[0]), ret_p1=float(fm.ret_p1[0]), ret_p5=float(fm.ret_p5[0]),
               max_dd=float(fm.max_dd[0]), shrunk_p50=float(fm.shrunk_p50[0]), shrunk_p1=float(fm.shrunk_p1[0]),
               res_p50=float(np.median(fm.resampled_p50[:, 0])), res_p1=float(np.median(fm.resampled_p1[:, 0])),
               res_p1_p10=float(np.percentile(fm.resampled_p1[:, 0], 10)))

# ── historical stress windows (monthly-rebalanced, net of TER) ─────────────
idx = pd.PeriodIndex([f"{y}-{m:02d}" for y, m in months], freq="M")
ALL = np.vstack([W, cur[None]])
port = R @ ALL.T                                   # (T, N)


def window_dd(a, b):
    sl = (idx >= pd.Period(a, "M")) & (idx <= pd.Period(b, "M"))
    lvl = np.vstack([np.ones((1, port.shape[1])), np.cumprod(1 + port[sl], axis=0)])
    return (lvl / np.maximum.accumulate(lvl, axis=0) - 1).min(axis=0)


STRESS = {"dotcom": ("Bolla dot-com", "2000-01", "2003-03"),
          "gfc": ("Crisi finanziaria", "2007-06", "2009-03"),
          "y2022": ("Inflazione e tassi", "2021-12", "2022-10")}
stress = {k: window_dd(a, b) for k, (_, a, b) in STRESS.items()}
lg = np.log1p(port)
c = np.vstack([np.zeros((1, port.shape[1])), np.cumsum(lg, axis=0)])
roll10 = np.expm1((c[120:] - c[:-120]) / 10)       # (T-119, N) real rolling 10y CAGRs
worst10 = roll10.min(axis=0)
worst10_start = [str(idx[i]) for i in roll10.argmin(axis=0)]

# ── fundamentals: per-asset judgements (Nov 2026) ─────────────────────────
# A premium rationale 1-5 · C valuation/cycle now 1-5 · regimes (G+I-, G+I+, G-I-, G-I+) -2..+2
# ai: rough look-through share in US mega-cap tech / AI theme · usd: unhedged USD share · ter: real TER
ASSETS = {
 "SP5A":  dict(A=5.0, C=2.0, reg=(2, 0, -2, -2),      ai=.38, usd=1.0, ter=.03),
 "WRDA":  dict(A=5.0, C=2.5, reg=(2, .5, -2, -2),     ai=.27, usd=.72, ter=.20),
 "WEBN":  dict(A=5.0, C=2.5, reg=(2, .5, -2, -2),     ai=.24, usd=.63, ter=.07),
 "MWEQ":  dict(A=4.5, C=3.5, reg=(1.5, 1, -2, -1.5),  ai=.03, usd=.35, ter=.20),
 "EXUS":  dict(A=5.0, C=3.5, reg=(1.5, 1, -2, -1.5),  ai=.05, usd=0.0, ter=.15),
 "LGAP":  dict(A=4.0, C=3.0, reg=(1, 1.5, -2, -1),    ai=0.0, usd=0.0, ter=.10),
 "PRAM":  dict(A=4.0, C=3.0, reg=(1.5, 1.5, -2, -1.5), ai=.15, usd=0.0, ter=.10),
 "IWMO":  dict(A=3.5, C=2.0, reg=(2, 1, -1.5, -1),    ai=.35, usd=.70, ter=.30),
 "IWVL":  dict(A=4.0, C=3.5, reg=(1, 2, -2, 0),       ai=.05, usd=.45, ter=.25),
 "MVOL":  dict(A=3.5, C=3.0, reg=(1, -.5, -1, -.5),   ai=.05, usd=.60, ter=.30),
 "XDWS":  dict(A=3.0, C=3.5, reg=(.5, -.5, -.5, 0),   ai=0.0, usd=.60, ter=.25),
 "HPRD":  dict(A=3.5, C=3.0, reg=(1, 0, -2, -2),      ai=.08, usd=.65, ter=.24),
 "GOVH":  dict(A=3.5, C=4.0, reg=(1, -2, 2, -2),      ai=0.0, usd=0.0, ter=.22),
 "GOLD":  dict(A=2.0, C=1.5, reg=(-1, 1, 1, 2),       ai=0.0, usd=0.0, ter=.11),
 "BTOP50": dict(A=3.5, C=3.5, reg=(0, 1, 1.5, 2),     ai=0.0, usd=1.0, ter=.75),
}
T = len(tickers)
NICHE = {"LGAP": 0.08, "XDWS": 0.10, "HPRD": 0.10, "PRAM": 0.15}
vec = lambda k: np.array([ASSETS[t][k] for t in tickers], float)
REG = np.array([ASSETS[t]["reg"] for t in tickers], float)       # (A, 4)
clip = lambda x: np.clip(x, 0.0, 1.0)


def quality(w, ret_p50, shrunk_p50):
    A = 100 * (w @ vec("A") - 1) / 4
    C = 100 * (w @ vec("C") - 1) / 4
    e = w @ REG                                                 # (4,) regime exposure
    spread = e.max() - e.min()
    B = 60 * clip((4 - spread) / 3) + 40 * clip((e.min() + 1.5) / 2)
    ai = float(w @ vec("ai"))
    ent = effective_n_types(w, tickers)
    # niche bets: a single sector / small region far above its weight in the world market
    niche = sum(max(0.0, w[tickers.index(t)] - cap) for t, cap in NICHE.items())
    D = 40 * clip(1 - ai / 0.25) + 30 * clip((ent - 2) / 6) + 30 * clip(1 - niche / 0.25)
    gap = (ret_p50 - shrunk_p50) * 100
    E = 100 * clip(1 - 0.35 * (gap - 1))
    ter = float(w @ vec("ter"))
    n_pos = int((w >= 0.02).sum())
    small = int(((w >= 0.005) & (w < 0.03)).sum())
    F = 50 * clip(1 - (ter - 0.15) / 0.30) + 50 * clip(1 - 0.10 * max(0, n_pos - 6) - 0.06 * small)
    Q = .20 * A + .25 * B + .20 * C + .15 * D + .10 * E + .10 * F
    return dict(Q=float(Q), A=float(A), B=float(B), C=float(C), D=float(D), E=float(E), F=float(F),
                regimes=[float(x) for x in e], ai=ai, ent=float(ent), niche=float(niche), gap_pp=float(gap), ter=ter,
                usd=float(w @ vec("usd")), n_pos=n_pos, small=small)


def sell_needed(target, k):
    """Share of the CURRENT portfolio to sell if new money = k x current value, no other sales."""
    return float(np.maximum(cur - target * (1 + k), 0).sum())


rows = []
for i, r in props.iterrows():
    w = W[i]
    q = quality(w, r.ret_p50, r.shrunk_p50)
    rows.append(dict(id=f"{r.band_lo*100:.1f}-{int(r['rank'])}", band=[r.band_lo, r.band_hi], rank=int(r["rank"]),
                     weights={t: round(float(x), 4) for t, x in zip(tickers, w) if x >= 0.0005},
                     ret_p50=r.ret_p50, ret_p1=r.ret_p1, ret_p5=r.ret_p5, max_dd=r.max_dd_p2_monthly,
                     shrunk_p50=r.shrunk_p50, shrunk_p1=r.shrunk_p1, res_p50=r.resampled_p50_med,
                     res_p1=r.resampled_p1_med, res_p1_p10=r.resampled_p1_p10,
                     stress={k: float(stress[k][i]) for k in STRESS}, worst10=float(worst10[i]),
                     worst10_start=worst10_start[i],
                     sell={str(k): sell_needed(w, k) for k in (0, 0.5, 1, 2)}, **q))
ic = len(props)
qc = quality(cur, current["ret_p50"], current["shrunk_p50"])
current.update(id="attuale", weights={t: round(float(x), 4) for t, x in zip(tickers, cur) if x > 0},
               stress={k: float(stress[k][ic]) for k in STRESS}, worst10=float(worst10[ic]),
               worst10_start=worst10_start[ic], **qc)
json.dump(dict(rows=rows, current=current, tickers=tickers, assets=ASSETS, window=cfgj["window"],
               stress_windows=STRESS), open(os.path.join(OUT, "menu.json"), "w"), indent=1, default=float)

# ── quick look ────────────────────────────────────────────────────────────
pd.set_option("display.width", 250)
df = pd.DataFrame(rows + [current]).set_index("id")
cols = ["ret_p50", "ret_p1", "max_dd", "shrunk_p50", "res_p1", "worst10", "Q", "A", "B", "C", "D", "E", "F", "ai", "ent", "n_pos"]
print(df[cols].round(3).to_string())
for r in rows + [current]:
    print(r["id"], ", ".join(f"{t} {x:.0%}" for t, x in sorted(r["weights"].items(), key=lambda kv: -kv[1]) if x >= 0.01),
          "| stress", {k: round(v, 2) for k, v in r["stress"].items()}, "| sell@0/1x", round(r.get("sell", {}).get("0", 0), 2), round(r.get("sell", {}).get("1", 0), 2))
