"""engine.ledger: identity, persistence, the common measurement, the board."""

import csv
import json
import os
import sqlite3

import numpy as np
import pytest

from engine import ledger as L
from engine.runinfo import write_status


# ═══════════════════════════════════════════════════════════════════════════
# Identity
# ═══════════════════════════════════════════════════════════════════════════

def test_canonical_weights_largest_remainder_sums_to_one():
    cw = L.canonical_weights({"a": 1, "b": 1, "c": 1})
    # 1/3 on a 1e-4 grid: 3333 units each, the one spare unit goes to the first in order
    assert cw == {"A": 0.3334, "B": 0.3333, "C": 0.3333}
    assert round(sum(cw.values()), 10) == 1.0


def test_canonical_weights_normalises_and_drops_zeros():
    assert L.canonical_weights({"x": 2.0, "y": 6.0, "z": 0.0}) == {"X": 0.25, "Y": 0.75}
    with pytest.raises(ValueError):
        L.canonical_weights({"x": 0.0})


def test_portfolio_id_ignores_order_case_and_float_noise():
    a = L.portfolio_id({"GOLD": 0.15, "SP5A": 0.85})
    assert a == L.portfolio_id({"sp5a": 0.85, "gold": 0.1499999999})
    assert a == L.portfolio_id({"SP5A": 1.7, "GOLD": 0.3})          # same after normalising
    assert a != L.portfolio_id({"GOLD": 0.16, "SP5A": 0.84})


def test_turnover_is_half_the_l1_distance():
    assert L.turnover({"A": 0.5, "B": 0.5}, {"A": 1.0}) == pytest.approx(0.5)
    assert L.turnover({"A": 1.0}, {"B": 1.0}) == pytest.approx(1.0)
    assert L.turnover({"A": 0.3, "B": 0.7}, {"A": 0.3, "B": 0.7}) == 0.0


def test_weights_vector_rejects_tickers_outside_universe():
    np.testing.assert_allclose(L.weights_vector({"B": 1.0}, ["A", "B"]), [0.0, 1.0])
    assert L.weights_vector({"C": 1.0}, ["A", "B"]) is None


# ═══════════════════════════════════════════════════════════════════════════
# Registry
# ═══════════════════════════════════════════════════════════════════════════

def test_add_dedupes_portfolios_and_sources(tmp_path):
    led = L.Ledger(str(tmp_path / "l.json"))
    pid, new = led.add({"A": 0.5, "B": 0.5}, {"kind": "research", "run": "r1", "detail": "x",
                                              "found": "2026-09-23T10:00:00"})
    assert new
    pid2, new2 = led.add({"B": 0.5, "A": 0.5000000001}, {"kind": "bands", "run": "b", "detail": "y",
                                                       "found": "2026-09-01T10:00:00"})
    assert pid2 == pid and not new2
    led.add({"A": 0.5, "B": 0.5}, {"kind": "bands", "run": "b", "detail": "y"})   # same source again
    e = led.portfolios[pid]
    assert len(e["sources"]) == 2
    assert e["first_seen"] == "2026-09-01T10:00:00"       # earliest source wins
    assert e["label"] == "r1 · x"


def test_save_load_roundtrip(tmp_path):
    led = L.Ledger(str(tmp_path / "l.json"), protocol=L.Protocol(n_sim=123, views=(("GOLD", 0.1),)))
    pid, _ = led.add({"A": 1.0}, {"kind": "library", "run": "libreria", "detail": "mine"})
    led.set_star(pid, True)
    led.current = "mine"
    led.save()
    back = L.Ledger.load(led.path)
    assert back.protocol == led.protocol
    assert back.protocol.key == led.protocol.key
    assert back.portfolios == led.portfolios
    assert back.current == "mine"


def test_protocol_key_changes_with_any_field():
    p = L.Protocol()
    assert p.key == L.Protocol.from_dict(p.to_dict()).key
    assert p.key != L.Protocol(seed=p.seed + 1).key
    assert p.key != L.Protocol(views=(("GOLD", 0.2),)).key


# ═══════════════════════════════════════════════════════════════════════════
# Measurement
# ═══════════════════════════════════════════════════════════════════════════

TICKERS = ["BND", "CASH", "STK"]
R_CASH = 0.002          # constant monthly return of the cash-like asset


def _ctx(seed=0, T=180, n_hist=6, data_shift=0.0):
    rng = np.random.default_rng(seed)
    stk = rng.normal(0.007, 0.045, T) + data_shift
    bnd = rng.normal(0.003, 0.015, T)
    R = np.column_stack([bnd, np.full(T, R_CASH), stk])
    proto = L.Protocol(n_sim=400, n_histories=n_hist, history_n_sim=200, views=(), rf=0.02,
                       worlds=("hist", "shrunk", "regime"), seed=11)
    return L.VerifyContext(
        protocol=proto, tickers=TICKERS, returns=R, window=("2000-01", "2014-12"),
        data_hash=L.data_hash(TICKERS, R), lo=np.zeros(3), hi=np.ones(3),
        types={"STK": "STOCK", "BND": "BOND", "CASH": "CASH"},
        ter=np.array([0.001, 0.0, 0.002]))


def test_measure_closed_form_for_a_riskless_asset():
    ctx = _ctx()
    m = L.measure(ctx, np.array([[0.0, 1.0, 0.0]]))[0]
    annual = (1 + R_CASH) ** 12 - 1
    tol = dict(abs=1e-7)          # the ledger stores metrics rounded to 7 decimals
    # every path compounds the same constant month
    assert m["ret_p50"] == pytest.approx(annual, **tol)
    assert m["ret_p5"] == pytest.approx(annual, **tol)
    assert m["max_dd"] == pytest.approx(0.0, abs=1e-12)
    assert m["ce_hist_g3"] == pytest.approx(annual, **tol)   # no risk: CE = the return, any gamma
    # 'shrunk' re-centres the mean on rf + Sharpe * vol = rf (vol is 0): monthly rf/12
    assert m["p50_shrunk"] == pytest.approx((1 + 0.02 / 12) ** 12 - 1, **tol)
    assert m["n_assets"] == 1 and m["eff_n_assets"] == pytest.approx(1.0)
    assert m["ter"] == pytest.approx(0.0)


def test_measure_is_identical_alone_or_in_a_batch():
    """Common random numbers: a portfolio verified later gets exactly the
    numbers it would have had in the first batch."""
    ctx = _ctx()
    W = np.array([[0.2, 0.3, 0.5], [0.6, 0.0, 0.4], [0.1, 0.1, 0.8], [0.0, 1.0, 0.0]])
    batch = L.measure(ctx, W)
    for i in range(len(W)):
        assert L.measure(ctx, W[i:i + 1])[0] == batch[i]


def test_measure_stop_returns_none():
    assert L.measure(_ctx(), np.array([[0.2, 0.3, 0.5]]), stop=lambda: True) is None


def test_verify_pending_records_and_status(tmp_path):
    ctx = _ctx()
    led = L.Ledger(str(tmp_path / "l.json"), protocol=ctx.protocol)
    a, _ = led.add({"STK": 0.6, "BND": 0.4}, {"kind": "manual", "detail": "a"})
    b, _ = led.add({"STK": 1.0}, {"kind": "manual", "detail": "b"})
    out, _ = led.add({"GOLD": 1.0}, {"kind": "manual", "detail": "outside"})
    seen = []
    n = L.verify_pending(led, ctx, chunk=1, progress=lambda d, t: seen.append((d, t)))
    assert n == 2 and seen[-1][1] == 2
    assert led.status_of(a, ctx.key, TICKERS) == "verified"
    assert led.status_of(out, ctx.key, TICKERS) == "outside"
    assert led.pending(ctx) == []
    assert L.Ledger.load(led.path).verifications[ctx.key]["results"][a] == led.verifications[ctx.key]["results"][a]

    # new data -> new key: earlier numbers kept but stale, nothing mixed
    ctx2 = _ctx(data_shift=0.001)
    assert ctx2.key != ctx.key
    assert led.status_of(a, ctx2.key, TICKERS) == "stale"
    assert sorted(led.pending(ctx2)) == sorted([a, b])
    assert len(led.verifications) == 1


# ═══════════════════════════════════════════════════════════════════════════
# Board
# ═══════════════════════════════════════════════════════════════════════════

def _board_ledger(tmp_path):
    led = L.Ledger(str(tmp_path / "l.json"), protocol=L.Protocol(gammas=(3.0,), tolerance=0.001))
    rows = {                      # weights, rs_mean_g3, max_dd
        "p1": ({"A": 1.0}, 0.050, 0.40),
        "p2": ({"A": 0.5, "B": 0.5}, 0.0495, 0.25),     # equivalent to p1, simpler? no: 2 holdings
        "p3": ({"B": 1.0}, 0.040, 0.10),
        "p4": ({"A": 0.7, "B": 0.3}, 0.035, 0.30),      # dominated by p2
    }
    ids = {}
    for name, (w, s, dd) in rows.items():
        pid, _ = led.add(w, {"kind": "manual", "detail": name})
        ids[name] = pid
        led.verifications.setdefault("K", {"results": {}})["results"][pid] = {
            "rs_mean_g3": s, "max_dd": dd, "ret_p50": s + 0.02}
    return led, ids


def test_board_frontier_equivalence_and_rank(tmp_path):
    led, ids = _board_ledger(tmp_path)
    out = L.board(led, "K", ["A", "B"], objectives=[("rs_mean_g3", "max"), ("max_dd", "min")], equiv_gamma=3.0)
    by = {r["id"]: r for r in out["rows"]}
    assert {k for k, i in ids.items() if by[i]["frontier"]} == {"p1", "p2", "p3"}
    assert {k for k, i in ids.items() if by[i]["equivalent"]} == {"p1", "p2"}
    assert by[ids["p1"]]["recommended"]                 # fewer holdings than p2
    assert [r["id"] for r in out["rows"]] == [ids["p1"], ids["p2"], ids["p3"], ids["p4"]]
    assert [r["rank"] for r in out["rows"]] == [1, 2, 3, 4]


def test_board_filters_and_rank_by(tmp_path):
    led, ids = _board_ledger(tmp_path)
    out = L.board(led, "K", ["A", "B"], objectives=[("rs_mean_g3", "max"), ("max_dd", "min")],
                  filters=[("w_A", "<=", 0.6)], rank_by="max_dd", equiv_gamma=3.0)
    by = {r["id"]: r for r in out["rows"]}
    assert not by[ids["p1"]]["passes"] and not by[ids["p4"]]["passes"]
    # among p2/p3 the best mean score is p2, and p3 (0.040) is not within 0.1 pp of it
    assert by[ids["p2"]]["recommended"] and not by[ids["p3"]]["equivalent"]
    assert [r["id"] for r in out["rows"][:2]] == [ids["p3"], ids["p2"]]   # lower drawdown first
    assert out["rows"][2]["rank"] is None


def test_board_turnover_from_current(tmp_path):
    led, ids = _board_ledger(tmp_path)
    out = L.board(led, "K", ["A", "B"], objectives=[], current_weights={"A": 1.0})
    by = {r["id"]: r for r in out["rows"]}
    assert by[ids["p1"]]["current"] and by[ids["p1"]]["metrics"]["turnover"] == 0.0
    assert by[ids["p3"]]["metrics"]["turnover"] == pytest.approx(1.0)


# ═══════════════════════════════════════════════════════════════════════════
# Harvesting
# ═══════════════════════════════════════════════════════════════════════════

def _fake_research_run(d, its):
    os.makedirs(d, exist_ok=True)
    db = sqlite3.connect(os.path.join(d, "research.sqlite"))
    db.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    db.execute("CREATE TABLE iterations (b INTEGER PRIMARY KEY, result TEXT, finished REAL)")
    conf = {"tickers": ["A", "B"], "lo": [0, 0], "hi": [1, 1], "spec": {"gammas": [3.0]}}
    db.execute("INSERT INTO meta VALUES ('config', ?)", (json.dumps(conf),))
    for b, w in enumerate(its):
        db.execute("INSERT INTO iterations VALUES (?, ?, ?)",
                   (b, json.dumps({"b": b, "weights": [w], "score": [0.0]}), 1_790_000_000.0 + b))
    db.commit()
    db.close()


def test_harvest_research_run_bagged_and_point(tmp_path):
    d = str(tmp_path / "research" / "r")
    _fake_research_run(d, [[0.2, 0.8], [0.4, 0.6]])
    led = L.Ledger(str(tmp_path / "l.json"))
    assert L.harvest_research_run(led, d) == 2        # bagged (= rounded) and the b=0 optimum
    ws = {e["sources"][0]["detail"]: e["weights"] for e in led.portfolios.values()}
    assert ws["bagged γ=3"] == {"A": 0.3, "B": 0.7}
    assert ws["ottimo storia reale γ=3"] == {"A": 0.2, "B": 0.8}
    assert L.harvest_research_run(led, d) == 0        # idempotent


def test_harvest_skips_running_research(tmp_path):
    d = str(tmp_path / "research" / "r")
    _fake_research_run(d, [[0.2, 0.8]])
    write_status(d, state="running", pid=os.getpid())
    assert L.harvest_research_run(L.Ledger(str(tmp_path / "l.json")), d) == 0


def test_harvest_band_run(tmp_path):
    d = tmp_path / "bands" / "f"
    d.mkdir(parents=True)
    with open(d / "proposals.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["band_lo", "band_hi", "rank", "A", "B", "eff_n_types", "ret_p50", "ret_p5",
                    "max_dd_p2_monthly", "shrunk_p50"])
        w.writerow([0.06, 0.065, 1, 0.25, 0.75, 1.5, 0.061, 0.02, 0.2, 0.05])
    led = L.Ledger(str(tmp_path / "l.json"))
    assert L.harvest_band_run(led, str(d)) == 1
    (e,) = led.portfolios.values()
    assert e["weights"] == {"A": 0.25, "B": 0.75}
    assert e["sources"][0]["detail"] == "fascia 6.0–6.5% #1"
