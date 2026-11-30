"""Every figure and number on the public site must exist and agree with results/."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def test_images_resolve():
    html = (DOCS / "index.html").read_text() + (DOCS / "methods.html").read_text()
    for src in re.findall(r'<img[^>]+src="([^"]+)"', html):
        if src.startswith("http"):
            continue
        assert (DOCS / src).exists() or (ROOT / src).exists(), src


def test_criteria_table_lists_every_criterion():
    html = (DOCS / "index.html").read_text()
    crit = json.loads((ROOT / "results" / "criteria.json").read_text())
    for c in crit["criteria"]:
        assert c["id"] in html, c["id"]


def test_headline_numbers_appear():
    html = (DOCS / "index.html").read_text()
    s = json.loads((ROOT / "results" / "summary.json").read_text())
    assert f"{s['rabat']['storm']:.1f}" in html
    assert f"{s['rabat']['ratio']:.0f}" in html


def test_dashboard_data_matches_summary():
    d = json.loads((DOCS / "data" / "dashboard.json").read_text())
    s = json.loads((ROOT / "results" / "summary.json").read_text())
    assert len(d["events"]) == s["n_events"]
    stations = {k for e in d["events"].values() for k in e["stations"]}
    assert len(stations) <= s["n_stations"]
