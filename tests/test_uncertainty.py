"""The intervals must bracket their point estimates, and the C1 ratio must match criteria.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    return json.loads((ROOT / "results" / "uncertainty.json").read_text())


def test_intervals_bracket_point_estimates():
    d = load()
    rows = list(d["gradient"].values()) + list(d["roti_rabat"].values())
    for r in rows:
        assert r["lo"] <= r["point"] <= r["hi"], r


def test_c1_point_matches_declared_value():
    d = load()
    crit = json.loads((ROOT / "results" / "criteria.json").read_text())
    c1 = next(c for c in crit["criteria"] if c["id"] == "C1")
    assert abs(d["roti_rabat"]["ratio"]["point"] - c1["value"]) < 0.15


def test_labelled_post_hoc():
    assert "Post-hoc" in load()["note"]
