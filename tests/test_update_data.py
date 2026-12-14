"""scripts/update_data.py: month-end selection and the FX consistency check (no network)."""
import datetime as dt
import importlib.util
import os

import pytest

from engine import config as cfg

_spec = importlib.util.spec_from_file_location("update_data", os.path.join(cfg.BASE_DIR, "scripts", "update_data.py"))
ud = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ud)


def test_last_complete_month():
    assert ud.last_complete_month(dt.date(2026, 12, 2)) == "2026-11"
    assert ud.last_complete_month(dt.date(2027, 1, 31)) == "2026-12"


def test_month_ends_keeps_the_last_quote_of_each_complete_month():
    daily = [("2026-10-30", 2.0), ("2026-10-31", 3.0), ("2026-11-02", 4.0),
             ("2026-11-30", 5.0), ("2026-12-01", 6.0), ("2026-10-01", 1.0)]
    assert ud.month_ends(daily, "2026-11") == [("2026-10", 3.0), ("2026-11", 5.0)]


def test_update_fx_appends_new_months_and_rejects_disagreement(tmp_path, monkeypatch):
    f = tmp_path / "EURUSD.csv"
    f.write_text("month,usd_per_eur,source\n2026-07,1.1485,ECB\n2026-08,1.1596,ECB\n")
    monkeypatch.setattr(cfg, "FX_FILE", str(f))
    assert ud.update_fx([("2026-08", 1.1596), ("2026-09", 1.1355)]) == 1
    assert f.read_text().splitlines()[-1].startswith("2026-09,1.1355,")
    assert ud.update_fx([("2026-09", 1.1355)]) == 0
    with pytest.raises(ValueError, match="2026-08"):
        ud.update_fx([("2026-08", 1.2)])
