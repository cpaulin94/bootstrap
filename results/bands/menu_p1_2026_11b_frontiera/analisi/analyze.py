"""Menu analysis for the gold <= 10% menu (Nov 2026).

Merges three band searches that share data, seeds and final draws, so every
number is comparable bit for bit:
  menu_p1_2026_11_oro10     the menu (gold <= 10%)
  menu_p1_2026_11_oro5div   low-gold alternatives (gold <= 5%), 2 per band
  menu_p1_2026_11_acquisti  reachable from the current portfolio WITHOUT selling
                            when new money = 0.5x its value

All three searches use the same diversity tie-breakers (data/diversity_sources.json).
Adds to the earlier analysis: two fundamental entropies in the quality score
(return sources, economic regimes), a gold component (less gold scores higher),
a "gold only keeps up with inflation" stress world, and how much has to be sold
to reach each portfolio. Writes ../menu.json."""
import json, os, sys
import numpy as np, pandas as pd

SCR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(SCR)
ROOT = os.path.abspath(os.path.join(OUT, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from engine.bands import finalize, sales_needed
from engine.data import _load_and_filter, align_on_common_dates, load_type_map, preload_returns
from engine.metrics import effective_n_sources, effective_n_types
from engine.objective import EvalSpec, evaluate
from engine.worlds import World, build_worlds, resample_history

RUNS = [("menu", "menu_p1_2026_11b_frontiera", ""), ("oro5", "menu_p1_2026_11b_oro5", "b"),
        ("acquisti", "menu_p1_2026_11b_acquisti", "A")]
DIV = json.load(open(os.path.join(ROOT, "data", "diversity_sources.json")))
DRY = os.environ.get("MENU_DRY")              # pipeline test on older runs: write menu.json there instead
if DRY:
    RUNS = [("menu", "menu_p1_2026_11", ""), ("oro5", "menu_p1_2026_11_oro5", "b")]
INJECTION = 0.5            # new money / current value, from the user (25 Nov 2026)
GOLD_CAP = 0.10
GOLD_INFL = 0.02           # gold's annual (geometric) return in the stress world: ECB inflation target

cfgj = json.load(open(os.path.join(OUT, "config.json")))
tickers = cfgj["tickers"]
frames = []
for kind, run, pre in RUNS:
    p = os.path.join(ROOT, "results", "bands", run, "proposals.csv")
    if not os.path.exists(p):
        print("missing", run)
        continue
    c = json.load(open(os.path.join(ROOT, "results", "bands", run, "config.json")))
    assert c["tickers"] == tickers and c["seed"] == cfgj["seed"] and c["n_sim_final"] == cfgj["n_sim_final"], run
    d = pd.read_csv(p)
    d["kind"], d["prefix"] = kind, pre
    frames.append(d)
props = pd.concat(frames, ignore_index=True)
W = props[tickers].to_numpy(float)
W = W / W.sum(axis=1, keepdims=True)

lib = json.load(open(".portfolio_library.json"))
cur = np.array([float(lib["real_love_corr"].get(t, 0.0)) for t in tickers]); cur /= cur.sum()

# ── current portfolio, same final seed / worlds / resampled histories as the runs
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

# ── stress world: gold only keeps up with inflation ───────────────────────
# Same months, same draws (same seed as the final 'hist' measurement), only gold's
# mean shifted: volatility, correlations and its behaviour in crises stay as in
# the data. So the difference from the historical numbers is exactly how much a
# portfolio relies on gold's 1999-2026 drift.
gi = tickers.index("GOLD")
g = R[:, gi]
geo = lambda x: float(np.expm1(12 * np.mean(np.log1p(x))))
lo_, hi_ = -0.02, 0.02
for _ in range(60):
    m = (lo_ + hi_) / 2
    lo_, hi_ = (m, hi_) if geo(g - g.mean() + m) < GOLD_INFL else (lo_, m)
Rg = R.copy()
Rg[:, gi] = g - g.mean() + m
gold_hist_geo = geo(g)
ALL = np.vstack([W, cur[None]])
s3 = EvalSpec(gammas=(3.0,), n_sim=cfgj["n_sim_final"], horizon_years=cfgj["horizon"], block=cfgj["block"])
eg = evaluate(ALL, [World("gold_infl", Rg)], s3, seed + 12345, monthly=True)
eh = evaluate(ALL, [worlds["hist"]], s3, seed + 12345, monthly=True)
gold_p50, gold_p1 = eg.ret_p50[0], eg.ret_p1[0]
# sanity: the hist re-measure must match the runs' own final numbers (same seed, same draws);
# the only gap is proposals.csv rounding the weights (measured ~1e-5, i.e. 0.001 points)
chk = np.abs(eh.ret_p1[0][:-1] - props["ret_p1"].to_numpy()).max()
assert chk < 1e-4, chk

# ── historical stress windows (monthly-rebalanced, net of TER) ─────────────
idx = pd.PeriodIndex([f"{y}-{mm:02d}" for y, mm in months], freq="M")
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

# ── fundamentals: per-asset judgements (Nov 2026), unchanged from the first menu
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
WEIGHTS = dict(A=.16, B=.22, C=.16, D=.18, E=.09, F=.09, G=.10)
_dreg = next(m for m in DIV["measures"] if m["name"] == "regimi")["loadings"]
assert all(list(ASSETS[t]["reg"]) == _dreg[t] for t in tickers), "regime judgements differ from data/diversity_sources.json"
vol = R.std(axis=0, ddof=0) * np.sqrt(12.0)
DIVL = {}
for m in DIV["measures"]:                      # same matrices as scripts/band_search.py --diversity
    L = np.array([m["loadings"][t] for t in tickers], float)
    L = np.maximum(L, 0) if m.get("positive_only") else L
    DIVL[m["name"]] = L * vol[:, None] if m.get("vol_weighted") else L
assert abs(sum(WEIGHTS.values()) - 1) < 1e-12
NICHE = {"LGAP": 0.08, "XDWS": 0.10, "HPRD": 0.10, "PRAM": 0.15}
vec = lambda k: np.array([ASSETS[t][k] for t in tickers], float)
REG = np.array([ASSETS[t]["reg"] for t in tickers], float)       # (A, 4)
clip = lambda x: np.clip(x, 0.0, 1.0)


def quality(w, ret_p50, shrunk_p50):
    A = 100 * (w @ vec("A") - 1) / 4
    C = 100 * (w @ vec("C") - 1) / 4
    e = w @ REG                                                 # (4,) regime exposure
    spread = e.max() - e.min()
    # regimes: how many of the four the portfolio has a winning engine for (entropy of positive parts)
    n_reg = float(effective_n_sources(w, DIVL["regimi"])[0])
    B = 40 * clip((4 - spread) / 3) + 25 * clip((e.min() + 1.5) / 2) + 35 * clip(n_reg - 3)
    ai = float(w @ vec("ai"))
    ent = effective_n_types(w, tickers)
    # return sources: volatility-weighted entropy over fundamental drivers (replaces effective_n_types,
    # which counts value, momentum, emerging... as separate classes although they are mostly equity beta)
    n_src = float(effective_n_sources(w, DIVL["fonti"])[0])
    # niche bets: a single sector / small region far above its weight in the world market
    niche = sum(max(0.0, w[tickers.index(t)] - cap) for t, cap in NICHE.items())
    D = 50 * clip((n_src - 2.5) / 2.5) + 25 * clip(1 - ai / 0.25) + 25 * clip(1 - niche / 0.25)
    gap = (ret_p50 - shrunk_p50) * 100
    E = 100 * clip(1 - 0.35 * (gap - 1))
    ter = float(w @ vec("ter"))
    n_pos = int((w >= 0.02).sum())
    small = int(((w >= 0.005) & (w < 0.03)).sum())
    F = 50 * clip(1 - (ter - 0.15) / 0.30) + 50 * clip(1 - 0.10 * max(0, n_pos - 6) - 0.06 * small)
    # G: less gold scores higher. The search rewards gold for its 1999-2026 run
    # (10%/yr, up in every crisis of the sample); this component is the explicit
    # counterweight against that overfitting: 100 with no gold, 0 at the 10% cap.
    gold = float(w[gi])
    G = 100 * clip(1 - gold / GOLD_CAP)
    parts = dict(A=A, B=B, C=C, D=D, E=E, F=F, G=G)
    Q = sum(WEIGHTS[k] * v for k, v in parts.items())
    return dict(Q=float(Q), **{k: float(v) for k, v in parts.items()},
                regimes=[float(x) for x in e], ai=ai, ent=float(ent), n_src=n_src, n_reg=n_reg, niche=float(niche), gap_pp=float(gap), ter=ter,
                usd=float(w @ vec("usd")), n_pos=n_pos, small=small, gold=gold)


def sell_needed(target, k):
    """Share of the CURRENT portfolio to sell if new money = k x current value, no other sales."""
    return float(sales_needed(cur, target, k)[0])


def zero_sale_injection(target):
    """Smallest new money (x current value) that reaches *target* by buying only; inf if a held asset is dropped."""
    held = cur > 1e-9
    if np.any(target[held] < 1e-6):
        return float("inf")
    return float(max(0.0, (cur[held] / target[held]).max() - 1))


def buy_list(target, k):
    """Purchases per asset, as a share of the CURRENT portfolio value, when new money = k x current
    and nothing is sold beyond what *target* forces (sales then add to the money to invest)."""
    buys = np.maximum(target * (1 + k) - cur, 0)
    return {t: float(b) for t, b in zip(tickers, buys) if b >= 0.0005}


rows = []
for i, r in props.iterrows():
    w = W[i]
    q = quality(w, r.ret_p50, r.shrunk_p50)
    rid = f"{r.prefix}{r.band_lo * 100:.2f}-{int(r['rank'])}"
    rows.append(dict(id=rid, kind=r.kind, band=[r.band_lo, r.band_hi], rank=int(r["rank"]),
                     level=None if pd.isna(r.get("level")) or r.get("level") == "" else float(r["level"]),
                     weights={t: round(float(x), 4) for t, x in zip(tickers, w) if x >= 0.0005},
                     ret_p50=r.ret_p50, ret_p1=r.ret_p1, ret_p5=r.ret_p5, max_dd=r.max_dd_p2_monthly,
                     shrunk_p50=r.shrunk_p50, shrunk_p1=r.shrunk_p1, res_p50=r.resampled_p50_med,
                     res_p1=r.resampled_p1_med, res_p1_p10=r.resampled_p1_p10,
                     gold_p50=float(gold_p50[i]), gold_p1=float(gold_p1[i]),
                     stress={k: float(stress[k][i]) for k in STRESS}, worst10=float(worst10[i]),
                     worst10_start=worst10_start[i],
                     sell={str(k): sell_needed(w, k) for k in (0, 0.5, 1, 2)},
                     k_zero=zero_sale_injection(w), buys=buy_list(w, INJECTION), **q))
ic = len(props)
qc = quality(cur, current["ret_p50"], current["shrunk_p50"])
current.update(id="attuale", weights={t: round(float(x), 4) for t, x in zip(tickers, cur) if x > 0},
               gold_p50=float(gold_p50[ic]), gold_p1=float(gold_p1[ic]),
               stress={k: float(stress[k][ic]) for k in STRESS}, worst10=float(worst10[ic]),
               worst10_start=worst10_start[ic], **qc)
# ── Pareto efficiency: within each kind, a portfolio is dominated if another one has at least the
# same median return, tail return (p1) and effective return sources, and is better in one of them.
P50_TOL = 0.001
for kind in {r["kind"] for r in rows}:
    rs = [r for r in rows if r["kind"] == kind]
    for r in rs:
        # median differences under 0.1 points are noise (bands are 0.25 wide), so they cannot save a
        # portfolio that is worse on both tail risk and diversification
        dom = [o["id"] for o in rs if o is not r and o["ret_p50"] >= r["ret_p50"] - P50_TOL
               and o["ret_p1"] >= r["ret_p1"] - 1e-9 and o["n_src"] >= r["n_src"] - 1e-9
               and (o["ret_p1"] > r["ret_p1"] + 1e-9 or o["n_src"] > r["n_src"] + 1e-9)]
        r["dominated_by"] = dom
    print(kind, "efficient", sum(not r["dominated_by"] for r in rs), "of", len(rs))
for r in rows:
    if r["dominated_by"]:
        print("  dominated", r["id"], "by", r["dominated_by"][:4])

# ── what the diversity tie-breakers cost: the gold <= 5% search was run twice, without
# (menu_p1_2026_11_oro5, this morning) and with them (menu_p1_2026_11_oro5div), same seeds and draws
tiebreak = []
pp = os.path.join(ROOT, "results", "bands", "menu_p1_2026_11_oro5_SKIP", "proposals.csv")
if os.path.exists(pp):
    pure = pd.read_csv(pp)
    Wp = pure[tickers].to_numpy(float); Wp /= Wp.sum(axis=1, keepdims=True)
    pure["n_src"] = effective_n_sources(Wp, DIVL["fonti"])
    pure["n_reg"] = effective_n_sources(Wp, DIVL["regimi"])
    div = [r for r in rows if r["kind"] == "oro5"]
    for b in sorted(pure.band_lo.unique()):
        a = pure[pure.band_lo == b]
        d = [r for r in div if abs(r["band"][0] - b) < 1e-9]
        if d:
            tiebreak.append(dict(band=float(b), pure_p1=float(a.ret_p1.max()), div_p1=max(r["ret_p1"] for r in d),
                                 pure_src=float(a.n_src.mean()), div_src=float(np.mean([r["n_src"] for r in d])),
                                 pure_reg=float(a.n_reg.mean()), div_reg=float(np.mean([r["n_reg"] for r in d]))))
    print("tie-break check:", json.dumps(tiebreak, indent=0))
json.dump(dict(rows=rows, current=current, tiebreak=tiebreak, tickers=tickers, assets=ASSETS, weights=WEIGHTS, diversity=DIV, window=cfgj["window"],
               stress_windows=STRESS, injection=INJECTION, gold_hist_geo=gold_hist_geo, gold_infl=GOLD_INFL,
               runs=[r for _, r, _ in RUNS]),
          open(DRY or os.path.join(OUT, "menu.json"), "w"), indent=1, default=float)

# ── quick look ────────────────────────────────────────────────────────────
pd.set_option("display.width", 260)
df = pd.DataFrame(rows + [current]).set_index("id")
df["s05"] = [r.get("sell", {}).get("0.5", np.nan) for r in rows] + [0]
cols = ["ret_p50", "ret_p1", "gold_p1", "shrunk_p50", "worst10", "gold", "s05", "k_zero", "n_src", "n_reg", "ent", "Q", "A", "B", "C", "D", "E", "F", "G"]
print(f"gold in sample {gold_hist_geo:.2%}/yr; stress world {GOLD_INFL:.0%}")
print(df[cols].round(3).to_string())
for r in rows + [current]:
    print(r["id"], ", ".join(f"{t} {x:.0%}" for t, x in sorted(r["weights"].items(), key=lambda kv: -kv[1]) if x >= 0.01),
          "| stress", {k: round(v, 2) for k, v in r["stress"].items()})
