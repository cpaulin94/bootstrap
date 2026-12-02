"""engine.runinfo: heartbeat, iteration-stream statistics, run listing."""

import os
import subprocess
import sys

import numpy as np
import pytest

from engine import runinfo
from engine.research import bagged_standard_error


def test_convergence_curve_matches_the_stopping_rule_on_every_prefix():
    rng = np.random.default_rng(3)
    W = rng.dirichlet(np.ones(5), size=(40, 2))          # (n, G, A)
    curve = runinfo.convergence_curve(W)
    assert curve[0] == np.inf
    for k in (2, 3, 10, 40):
        ref = bagged_standard_error([{"weights": w} for w in W[:k]])
        assert curve[k - 1] == pytest.approx(ref, rel=1e-9)


def test_convergence_curve_hand_computed():
    W = np.array([[[0.1, 0.9]], [[0.3, 0.7]]])
    # sd (ddof=1) of [0.1, 0.3] = 0.1414..., / sqrt(2) = 0.1
    assert runinfo.convergence_curve(W)[1] == pytest.approx(0.1)


def test_bagged_path_is_the_running_mean():
    W = np.array([[[1.0, 0.0]], [[0.0, 1.0]], [[0.5, 0.5]]])
    bp = runinfo.bagged_path(W, [1, 2, 3])
    np.testing.assert_allclose(bp[:, 0, :], [[1, 0], [0.5, 0.5], [0.5, 0.5]])


def test_checkpoints():
    assert runinfo.checkpoints(5) == [1, 2, 3, 4, 5]
    c = runinfo.checkpoints(5000, max_points=50)
    assert c[0] == 1 and c[-1] == 5000 and len(c) <= 51 and c == sorted(set(c))


def test_status_and_run_state(tmp_path):
    d = str(tmp_path)
    assert runinfo.run_state(d) == "finished"           # no heartbeat: an old run
    runinfo.write_status(d, state="running", pid=os.getpid(), iterations=1)
    st = runinfo.write_status(d, iterations=2)
    assert st["iterations"] == 2 and st["pid"] == os.getpid()   # merged, not replaced
    assert runinfo.run_state(d) == "running"
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    runinfo.write_status(d, pid=dead.pid)
    assert runinfo.run_state(d) == "interrupted"
    runinfo.write_status(d, state="finished")
    assert runinfo.run_state(d) == "finished"


REPORT = """# Proposte per fascia di rendimento

- Universo: BTOP50≤15%, GOLD≤15%, SP5A≤30%
- Finestra storica: 1999-01 → 2026-06 (330 mesi)
- Rendimento = CAGR **mediano** a 10 anni ... Rischio minimizzato: **drawdown massimo nel 2% peggiore**
- Proposte nella stessa fascia distanti almeno **30%** (quota)
- **mediano**: storia reale, 50,000 simulazioni per portafoglio con un seed nuovo

## Portafoglio attuale: real_love_corr

## Fascia 6.0% – 6.5%
## Fascia 6.5% – 7.0%
"""


def test_band_config_from_an_old_report(tmp_path):
    (tmp_path / "report.md").write_text(REPORT, encoding="utf-8")
    c = runinfo._band_config(str(tmp_path))
    assert c["tickers"] == ["BTOP50", "GOLD", "SP5A"]
    assert c["hi"] == [0.15, 0.15, 0.30]
    assert c["window"] == ["1999-01", "2026-06"]
    assert c["bands"] == [(0.06, 0.065), (0.065, 0.07)]
    assert c["risk"] == "max_dd" and c["min_turnover"] == 0.30
    assert c["n_sim_final"] == 50_000 and c["current"] == "real_love_corr"


def test_list_runs_and_tail(tmp_path):
    d = tmp_path / "bands" / "b1"
    d.mkdir(parents=True)
    (d / "proposals.csv").write_text("band_lo,band_hi,rank\n0.06,0.065,1\n0.06,0.065,2\n")
    (d / "report.md").write_text(REPORT, encoding="utf-8")
    (d / "band_search.log").write_text("\n".join(f"line {i}" for i in range(100)))
    runs = runinfo.list_runs(str(tmp_path))
    assert [(r["kind"], r["name"], r["proposals"], r["state"]) for r in runs] == [("bands", "b1", 2, "finished")]
    assert runinfo.tail(str(d / "band_search.log"), 3) == ["line 97", "line 98", "line 99"]


def test_run_detail_rejects_path_tricks(tmp_path):
    with pytest.raises(ValueError):
        runinfo.run_detail("research", "../etc", str(tmp_path))
    with pytest.raises(ValueError):
        runinfo.run_detail("other", "x", str(tmp_path))
