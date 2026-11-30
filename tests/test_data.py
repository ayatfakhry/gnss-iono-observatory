"""Provenance and file-level checks on the processed data."""
import hashlib
import json
import pathlib

import numpy as np
import pandas as pd
import pytest

from gnssobs.ephemeris import sat_ecef
from gnssobs.ionex import read_ionex

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def test_manifest_covers_every_data_file():
    man = json.loads((DATA / "manifest.json").read_text())
    listed = {e["path"] for e in man["files"]}
    on_disk = {str(p.relative_to(ROOT)) for p in DATA.rglob("*")
               if p.is_file() and "raw" not in p.parts and p.name != "manifest.json"}
    assert on_disk <= listed, sorted(on_disk - listed)[:5]


def test_manifest_hashes_match():
    man = json.loads((DATA / "manifest.json").read_text())
    for e in man["files"][:200]:
        p = ROOT / e["path"]
        assert p.exists(), e["path"]
        assert p.stat().st_size == e["bytes"], e["path"]
        if e["bytes"] < 2_000_000:
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            assert h == e["sha256"], e["path"]


def test_ionex_maps_are_well_formed():
    lats, lons, maps = read_ionex(str(DATA / "ionex" / "COD0OPSFIN_20241310000_01D_01H_GIM.INX.gz"))
    assert len(maps) in (24, 25)       # 24 hourly maps, the last one wraps to 00 UTC
    assert len(lats) == 71 and len(lons) == 73          # 2.5 deg latitude, 5 deg longitude
    grid = maps[12][1]
    assert np.isfinite(grid).all()
    assert 0 < np.nanmax(grid) < 200                    # TECU


def test_kepler_solver_gives_a_gps_orbit_radius():
    n = [0.0] * 22
    a = 26560e3
    n[7] = np.sqrt(a)          # sqrt(A)
    n[5] = 0.01                # eccentricity
    n[12] = 0.96               # i0
    n[8] = 0.0                 # toe
    e = (pd.Timestamp("2024-05-10"), n, [0.0, 0.0, 0.0])
    pos = sat_ecef(e, pd.Timestamp("2024-05-10 01:00:00"))
    assert 25_500e3 < np.linalg.norm(pos) < 27_500e3
