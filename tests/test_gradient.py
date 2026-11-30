"""The gradient conversion and the IONEX sampling, against known answers."""
import numpy as np
import pandas as pd
import pytest

from gnssobs import gradient
from gnssobs.ionex import vtec_at

MAP = "data/ionex/COD0OPSFIN_20241310000_01D_01H_GIM.INX.gz"


def synthetic(slope=0.5):
    lats = np.arange(87.5, -87.6, -2.5)
    lons = np.arange(0.0, 360.0, 5.0)
    grid = 10.0 + slope * lats[:, None] * np.ones((1, len(lons)))
    return lats, lons, grid


def test_one_tecu_is_16_cm_at_l1():
    assert abs(gradient.TECU_TO_M_L1 - 0.1624) < 1e-3


def test_known_north_gradient():
    lats, lons, grid = synthetic(0.5)
    _, mm_km = gradient.gradient_at(lats, lons, grid, 20.0, 10.0)
    expected = 0.5 / gradient.KM_PER_DEG * gradient.TECU_TO_M_L1 * 1000.0
    assert mm_km == pytest.approx(expected, rel=0.01)


def test_flat_field_has_no_gradient():
    lats, lons, grid = synthetic(0.0)
    tecu_km, mm_km = gradient.gradient_at(lats, lons, grid, 20.0, 10.0)
    assert tecu_km < 1e-9 and mm_km < 1e-6


def test_grid_node_is_reproduced():
    lats, lons, grid = synthetic(0.5)
    assert vtec_at(lats, lons, grid, 20.0, 10.0) == pytest.approx(10.0 + 0.5 * 20.0)


def test_real_map_series():
    df = gradient.station_series(MAP, 34.0, -6.9)   # Rabat
    assert len(df) in (24, 25)          # the last map is hour 0 of the next day
    assert set(range(24)) <= set(df.hour)
    assert df.vtec.between(0, 200).all()
    assert (df.grad_mm_per_km > 0).all()
    # 1 TECU per 100 km is 1.6 mm/km, so a 2.5 by 5 degree map cannot exceed a few tens of mm/km
    assert df.grad_mm_per_km.max() < 60
