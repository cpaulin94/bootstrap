"""End-to-end run of scripts/research.py on a tiny budget."""

import importlib.util
import json
import os

import numpy as np

from engine import config as cfg
from engine.research import bagged_standard_error

_spec = importlib.util.spec_from_file_location(
    "research_script", os.path.join(cfg.BASE_DIR, "scripts", "research.py"))
research = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(research)


def test_bagged_standard_error():
    res = [{"weights": [[0.1, 0.9]]}, {"weights": [[0.3, 0.7]]}]
    # sd (ddof=1) of [0.1, 0.3] is 0.1414; / sqrt(2) = 0.1
    np.testing.assert_allclose(bagged_standard_error(res), 0.1)
    assert bagged_standard_error(res[:1]) == float("inf")


def test_research_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "RESULTS_DIR", str(tmp_path))
    library = tmp_path / "library.json"
    library.write_text(json.dumps({"my_portfolio": {"WRDA": 0.6, "GOVH": 0.3, "GOLD": 0.1}}))
    monkeypatch.setattr(research, "LIBRARY_FILE", str(library))
    args = ["--name", "t", "--hours", "0.02", "--workers", "2", "--population", "60",
            "--generations", "2", "--n-sim", "100", "--n-sim-final", "200",
            "--val-histories", "4", "--val-n-sim", "100", "--min-iters", "4",
            "--converge-tol", "1.0", "--view", "GOLD=0.1", "--current", "my_portfolio",
            "--gammas", "2", "5"]
    research.main(args)
    out = tmp_path / "research" / "t"
    report = (out / "report.md").read_text()
    assert "Choose your γ" in report and "my_portfolio" in report
    assert "## γ = 5" in report
    # resuming with the same settings adds iterations instead of starting over
    store_n = len(research.Store(str(out / "research.sqlite"), *_hash(args), False).results())
    assert store_n >= 4


def _hash(args):
    import hashlib
    import json
    ctx, config = research.build_context(research.parse_args(args))
    return hashlib.sha1(json.dumps(config, sort_keys=True).encode()).hexdigest(), config
