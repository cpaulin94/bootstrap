"""Currency handling and MSCI xlsx parsing in scripts/preprocess.py."""

import csv
import importlib.util
import os
import zipfile

import numpy as np
import pytest

from engine import config as cfg

_spec = importlib.util.spec_from_file_location(
    "preprocess", os.path.join(cfg.BASE_DIR, "scripts", "preprocess.py"))
pp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pp)



# These tests check preprocess.py against the real raw exports, which are not redistributed
# in this repository (see data/README.md). They run when the raw files are present locally.
requires_raw = pytest.mark.skipif(
    not (os.path.exists(os.path.join(cfg.RAW_MSCI_DIR, "XDWS.xlsx"))
         and os.path.isdir(cfg.RAW_EXT_DIR) and os.path.isdir(cfg.RAW_DIR)),
    reason="raw market data not present (not redistributed; see data/README.md)")

def test_usd_to_eur_compounds_asset_and_fx_returns():
    rows = [("12/1998", 100.0), ("01/1999", 110.0), ("02/1999", 99.0)]
    fx = {"12/1998": 1.20, "01/1999": 1.10, "02/1999": 1.32}
    out = pp._to_eur(rows, "USD", fx)
    np.testing.assert_allclose([p for _, p in out], [100 / 1.20, 110 / 1.10, 99 / 1.32])
    # EUR return == (1 + USD return) * (1 + return of USD measured in EUR) - 1
    r_usd = 110 / 100 - 1
    r_fx = 1.20 / 1.10 - 1
    np.testing.assert_allclose(out[1][1] / out[0][1] - 1, (1 + r_usd) * (1 + r_fx) - 1)


def test_eur_passthrough_missing_fx_dropped_and_errors():
    rows = [("11/1998", 90.0), ("12/1998", 100.0), ("01/1999", 110.0)]
    fx = {"12/1998": 1.2, "01/1999": 1.1}
    assert pp._to_eur(rows, "EUR", {}) == rows
    assert [d for d, _ in pp._to_eur(rows, "USD", fx)] == ["12/1998", "01/1999"]
    with pytest.raises(ValueError, match="gap"):
        pp._to_eur(rows, "USD", {"11/1998": 1.0, "01/1999": 1.0})
    with pytest.raises(ValueError, match="Unsupported"):
        pp._to_eur(rows, "GBP", fx)


def _write_xlsx(path, currency):
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    strings = ["Currency:", currency, "Date", "Some Index", "1998-12-31", "1999-01-29"]
    sst = f'<sst {ns}>' + "".join(f"<si><t>{s}</t></si>" for s in strings) + "</sst>"
    sheet = (f'<worksheet {ns}><sheetData>'
             '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
             '<row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2" t="s"><v>3</v></c></row>'
             '<row r="3"><c r="A3" t="s"><v>4</v></c><c r="B3"><v>99.5</v></c></row>'
             '<row r="4"><c r="A4" t="s"><v>5</v></c><c r="B4"><v>101.25</v></c></row>'
             '</sheetData></worksheet>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml", sst)
        z.writestr("xl/worksheets/sheet1.xml", sheet)


def test_parse_msci_xlsx(tmp_path):
    p = tmp_path / "X.xlsx"
    _write_xlsx(p, "USD")
    rows, cur = pp._parse_msci_xlsx(str(p))
    assert cur == "USD"
    assert rows == [("12/1998", 99.5), ("01/1999", 101.25)]


@requires_raw
def test_repo_currency_table_matches_sources():
    _, cur = pp._load_ter_table(cfg.TER_FILE)
    assert cur["XDWS"] == "USD" and cur["BTOP50"] == "USD"
    assert {t for t, c in cur.items() if c != "EUR"} == {"XDWS", "BTOP50"}
    _, file_cur = pp._parse_msci_xlsx(os.path.join(cfg.RAW_MSCI_DIR, "XDWS.xlsx"))
    assert file_cur == cur["XDWS"]


@requires_raw
def test_standard_xdws_is_the_eur_conversion_of_the_raw_index():
    raw, _ = pp._parse_msci_xlsx(os.path.join(cfg.RAW_MSCI_DIR, "XDWS.xlsx"))
    fx = pp._load_fx(cfg.FX_FILE)
    raw = dict(raw)
    with open(os.path.join(cfg.STANDARD_DIR, "XDWS.csv"), newline="") as f:
        for row in csv.DictReader(f):
            d = row["month_year"]
            if d in raw:                   # later months come from raw_update/ (tested below)
                assert float(row["price_eur"]) == pytest.approx(raw[d] / fx[d], rel=1e-6)


def test_load_update_converts_and_grosses_up_only_etf_prices(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "RAW_UPDATE_DIR", str(tmp_path))
    (tmp_path / "I.csv").write_text("month,price,currency,net_of_ter\n2026-08,100,USD,0\n2026-09,110,USD,0\n")
    (tmp_path / "E.csv").write_text("month,price,currency,net_of_ter\n2026-08,20,EUR,1\n2026-09,21,EUR,1\n")
    rows, gross, _ = pp._load_update("I", 0.25, {"08/2026": 1.25, "09/2026": 1.10})
    np.testing.assert_allclose([p for _, p in rows], [80.0, 100.0])
    assert gross == 0.0                                   # an index level: no fund fee inside
    rows, gross, _ = pp._load_update("E", 0.25, {})
    assert rows == [("08/2026", 20.0), ("09/2026", 21.0)] and gross == 0.25
    assert pp._load_update("missing", 0.25, {}) is None


@requires_raw
def test_standard_xdws_after_the_raw_export_follows_the_update():
    """Months after raw_msci/XDWS.xlsx are chained from raw_update/XDWS.csv (MSCI USD Net)."""
    path = os.path.join(cfg.RAW_UPDATE_DIR, "XDWS.csv")
    if not os.path.exists(path):
        pytest.skip("no raw_update/XDWS.csv")
    raw = dict(pp._parse_msci_xlsx(os.path.join(cfg.RAW_MSCI_DIR, "XDWS.xlsx"))[0])
    upd, _, _ = pp._load_update("XDWS", 0.25, pp._load_fx(cfg.FX_FILE))
    upd = dict(upd)
    with open(os.path.join(cfg.STANDARD_DIR, "XDWS.csv"), newline="") as f:
        std = [(r["month_year"], float(r["price_eur"])) for r in csv.DictReader(f)]
    later = [(a, b) for a, b in zip(std, std[1:]) if b[0] not in raw]
    assert later
    for (d0, p0), (d1, p1) in later:
        assert p1 / p0 == pytest.approx(upd[d1] / upd[d0], rel=1e-7)   # standard/ keeps 6 decimals


def test_etf_extension_chains_returns_and_grosses_up_ter(tmp_path):
    ext = [("03/2023", 50.0), ("04/2023", 20.0), ("05/2023", 22.0), ("06/2023", 21.0)]
    rows = [("03/2023", 1000.0), ("04/2023", 1010.0)]
    out = pp._chain_extension(rows, ext, 1.2, "X")
    g = 1.012 ** (1 / 12)
    assert [d for d, _ in out] == ["03/2023", "04/2023", "05/2023", "06/2023"]
    np.testing.assert_allclose(out[2][1], 1010.0 * 22 / 20 * g)       # level of the ETF is irrelevant
    np.testing.assert_allclose(out[3][1] / out[2][1], 21 / 22 * g)
    # after _write_standard deducts the same TER, the net return is the ETF's own
    np.testing.assert_allclose((out[3][1] / out[2][1]) / g - 1, 21 / 22 - 1)


def test_etf_extension_needs_the_splice_month():
    with pytest.raises(ValueError, match="cannot be chained"):
        pp._chain_extension([("04/2023", 1.0)], [("05/2023", 22.0)], 0.2, "X")


def test_index_extension_is_not_grossed_up():
    out = pp._chain_extension([("04/2023", 100.0)], [("04/2023", 10.0), ("05/2023", 11.0)], 0.0, "X")
    np.testing.assert_allclose(out[-1][1], 110.0)


def test_load_extension_formats(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "RAW_EXT_DIR", str(tmp_path))
    (tmp_path / "A.csv").write_text("month,price_eur\n2023-04,20.0\n2023-05,22.0\n")
    rows, gross, _ = pp._load_extension("A", 0.3, {})
    assert rows == [("04/2023", 20.0), ("05/2023", 22.0)] and gross == 0.3
    _write_xlsx(tmp_path / "B.xlsx", "USD")
    rows, gross, _ = pp._load_extension("B", 0.3, {"12/1998": 2.0, "01/1999": 1.0})
    assert gross == 0.0
    np.testing.assert_allclose([p for _, p in rows], [99.5 / 2.0, 101.25 / 1.0])
    assert pp._load_extension("C", 0.3, {}) is None


@requires_raw
def test_govh_follows_the_held_etf_from_its_launch():
    """GOVH is in PREFER_EXTENSION: from 12/2017 its net monthly returns are the
    held ETF's own returns (grossed up by TER, then TER deducted again)."""
    assert "GOVH" in pp.PREFER_EXTENSION
    etf = {}
    with open(os.path.join(cfg.RAW_EXT_DIR, "GOVH.csv"), newline="") as f:
        for r in csv.DictReader(f):
            etf[f"{r['month'][5:]}/{r['month'][:4]}"] = float(r["price_eur"])
    std = {}
    with open(os.path.join(cfg.STANDARD_DIR, "GOVH.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if r["month_return_after_TER"]:
                std[r["month_year"]] = float(r["month_return_after_TER"])
    months = list(etf)
    for prev, cur in zip(months, months[1:]):
        assert std[cur] == pytest.approx(etf[cur] / etf[prev] - 1, abs=1e-7)
