"""The research dashboard's backend (no Tk, no sockets) and run control."""

import json
import os
import urllib.request

import pytest

from bootstrap_gui import research_runs as R
from bootstrap_gui.research_server import ResearchServer
from bootstrap_gui.research_service import ResearchService


@pytest.fixture
def svc(tmp_path):
    lib = {"mine": {"SP5A": 0.6, "GOVH": 0.4}, "other": {"GOLD": 0.2, "WRDA": 0.8}}
    saved = {}
    s = ResearchService(results_dir=str(tmp_path), library_get=lambda: lib,
                        library_add=lambda n, w: saved.__setitem__(n, w))
    s.saved = saved
    return s


def test_state_board_and_actions(svc):
    counts = svc.harvest()
    assert counts["library"] == 2 and counts["baseline"] == 2
    code, st = svc.handle("GET", "/api/state", {}, None)
    assert code == 200 and st["counts"]["discovered"] == 4 and st["counts"]["pending"] == 4
    assert st["data"]["months"] > 100

    code, b = svc.handle("POST", "/api/board", {}, {"objectives": [["max_dd", "min"]]})
    assert code == 200 and b["rows"] == []            # nothing verified yet

    code, r = svc.handle("POST", "/api/action", {}, {"type": "set_current", "name": "mine"})
    assert code == 200 and svc.ledger.current == "mine"
    pid = next(iter(svc.ledger.portfolios))
    assert svc.handle("POST", "/api/action", {}, {"type": "star", "id": pid})[0] == 200
    assert svc.ledger.portfolios[pid]["starred"]
    assert svc.handle("POST", "/api/action", {}, {"type": "save_library", "id": pid, "name": "x"})[0] == 200
    assert svc.saved["x"] == svc.ledger.portfolios[pid]["weights"]
    code, p = svc.handle("GET", "/api/portfolio", {"id": pid}, None)
    assert code == 200 and p["status"] == "pending"


def test_api_errors(svc):
    assert svc.handle("GET", "/api/nope", {}, None)[0] == 404
    assert svc.handle("GET", "/api/portfolio", {"id": "missing"}, None)[0] == 404
    assert svc.handle("POST", "/api/action", {}, {"type": "bogus"})[0] == 400
    assert svc.handle("POST", "/api/action", {}, {"type": "set_current", "name": "not-there"})[0] == 400
    assert svc.handle("GET", "/api/run", {"kind": "research", "name": "../x"}, None)[0] == 400


def test_server_serves_page_and_rejects_foreign_host(svc):
    srv = ResearchServer(svc)
    url = srv.start()
    try:
        page = urllib.request.urlopen(url).read().decode()
        assert "research.js" in page
        st = json.loads(urllib.request.urlopen(url + "api/state").read())
        assert "counts" in st
        req = urllib.request.Request(url + "api/state", headers={"Host": "evil.example"})
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 403
    finally:
        srv.stop()


def test_build_command_research_and_bands():
    a = R.build_command(R.RunRequest(name="n1", caps={"GOLD": 0.15}, views={"GOLD": 0.1},
                                     gammas=[2.0, 5.0], current="mine"))
    s = " ".join(a)
    assert "scripts/research.py" in s and "--cap GOLD=0.15" in s and "--view GOLD=0.1" in s
    assert "--gammas 2 5" in s and "--current mine" in s and "--fresh" not in s
    b = " ".join(R.build_command(R.RunRequest(kind="bands", name="f", band_min=0.06, band_max=0.07)))
    assert "band_search.py" in b and "--band-min 0.06" in b and "--band-max 0.07" in b
    with pytest.raises(ValueError):
        R.build_command(R.RunRequest(name="../bad"))


def test_parse_helpers():
    assert R.parse_assignments("GOLD=15%, btop50=0.15") == {"GOLD": 0.15, "BTOP50": 0.15}
    assert R.parse_assignments("GOLD=20") == {"GOLD": 0.20}      # > 1 means percent
    assert R.parse_assignments("  ") == {}
    with pytest.raises(ValueError):
        R.parse_assignments("GOLD")
    assert R.parse_numbers("2, 3 5") == [2.0, 3.0, 5.0]


def test_stop_run_ignores_finished(tmp_path):
    os.makedirs(tmp_path / "research" / "r")
    assert R.stop_run("research", "r", str(tmp_path)) is False
