"""The published criteria must stay consistent with the data they were computed from."""
import importlib.util
import json
import pathlib

import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def crit():
    return json.loads((ROOT / "results" / "criteria.json").read_text())


@pytest.fixture(scope="module")
def summary():
    return json.loads((ROOT / "results" / "summary.json").read_text())


def test_seven_criteria_numbered(crit):
    ids = [c["id"] for c in crit["criteria"]]
    assert ids == [f"C{i}" for i in range(1, 8)]


def test_each_criterion_is_complete(crit):
    for c in crit["criteria"]:
        assert c["question"].strip() and c["metric"].strip() and c["threshold"].strip()
        assert c["verdict"] in ("pass", "fail")
        assert c["display"]


def test_counts_match(crit, summary):
    n = len(crit["criteria"])
    counts = summary["counts"]
    assert counts["total"] == n
    assert counts["pass_"] + counts["null_confirmed"] + counts["fail"] == n
    assert counts["fail"] == sum(1 for c in crit["criteria"] if c["verdict"] == "fail")


def test_failures_are_kept(crit):
    failed = [c["id"] for c in crit["criteria"] if c["verdict"] == "fail"]
    assert failed, "a criteria table with no failures is suspicious for this data set"
    md = (ROOT / "results" / "criteria.md").read_text()
    for cid in failed:
        assert cid in md


def test_c1_recomputes_from_the_hourly_data(summary):
    roti = pd.concat(pd.read_csv(f) for f in (ROOT / "data").glob("roti_*.csv"))
    roti = roti.drop_duplicates(["station", "year", "doy", "hour"])
    win = roti[roti.hour.between(17, 23)]
    storm = win[(win.station == "RABT") & (win.doy == 131)].roti.max()
    quiet = win[(win.station == "RABT") & win.doy.isin([128, 129, 130])].groupby("doy").roti.max().max()
    assert storm == pytest.approx(summary["rabat"]["storm"], abs=0.01)
    assert quiet == pytest.approx(summary["rabat"]["quiet"], abs=0.01)
    assert round(storm / quiet, 1) == summary["rabat"]["ratio"]


def test_caveat_is_stated(crit):
    assert "not a blind" in crit["caveat"]
