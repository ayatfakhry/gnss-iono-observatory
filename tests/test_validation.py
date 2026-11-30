"""The cross-centre numbers must stay inside a plausible range and stay labelled post-hoc."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    return json.loads((ROOT / "results" / "validation.json").read_text())


def test_labelled_post_hoc():
    assert "Post-hoc" in load()["note"]


def test_covers_every_station_day():
    d = load()
    assert d["samples"] == d["stations"] * 4          # 13 stations, one storm day and three quiet days


def test_gradient_agrees_between_centres():
    d = load()
    assert 0.5 < d["gradient_median_ratio_esa_over_code"] < 1.5


def test_vtec_rms_is_reported_in_tecu():
    d = load()
    assert 0 < d["vtec_rms_median"] < 20
