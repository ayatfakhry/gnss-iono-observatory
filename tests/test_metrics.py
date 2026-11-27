import numpy as np, pandas as pd, sys
sys.path.insert(0, "src")
from gnssobs import metrics as m
from gnssobs.ephemeris import elevation_deg

def _l4(stec_tecu):
    idx = pd.date_range("2024-05-10", periods=len(stec_tecu), freq="30s")
    return pd.DataFrame({"G01": -np.asarray(stec_tecu) * m.K}, index=idx)

def test_smooth_ramp_has_zero_roti():
    l4 = _l4(np.linspace(10, 12, 200))
    assert np.nanmax(m.roti(l4).values) < 1e-9

def test_irregular_tec_gives_positive_roti():
    rng = np.random.default_rng(0)
    l4 = _l4(10 + np.cumsum(rng.normal(0, 0.2, 200)))
    assert np.nanmean(m.roti(l4).values) > 0.1

def test_slip_detected():
    s = np.linspace(10, 11, 100); s[50:] += 30
    assert m.slip_mask(_l4(s)).sum().sum() == 1

def test_elevation_zenith():
    rec = np.array([6378137.0, 0, 0]); sat = rec + np.array([2e7, 0, 0])
    assert abs(elevation_deg(rec, sat) - 90) < 1e-6

def test_mp1_zero_for_clean_signal():
    n = 100; idx = pd.date_range("2024-05-10", periods=n, freq="30s")
    rng_m = 2.2e7 + np.linspace(0, 1000, n)
    iono = 5.0
    l1 = (rng_m - iono) / m.L1W; l2 = (rng_m - iono * m.ALPHA) / m.L2W
    c1 = rng_m + iono
    df = lambda x: pd.DataFrame({"G01": x}, index=idx)
    slips = m.slip_mask(m.geometry_free(df(l1), df(l2)))
    mp = m.multipath_mp1(df(c1), df(l1), df(l2), slips)
    assert m.rms(mp) < 1e-3

def test_mp1_detects_code_noise():
    n = 200; idx = pd.date_range("2024-05-10", periods=n, freq="30s")
    rng = np.random.default_rng(1); r = 2.2e7 + np.linspace(0, 1000, n)
    l1 = r / m.L1W; l2 = r / m.L2W; c1 = r + rng.normal(0, 0.5, n)
    df = lambda x: pd.DataFrame({"G01": x}, index=idx)
    slips = m.slip_mask(m.geometry_free(df(l1), df(l2)))
    assert 0.3 < m.rms(m.multipath_mp1(df(c1), df(l1), df(l2), slips)) < 0.8


def test_parse_nav2_roundtrip(tmp_path):
    from gnssobs.legacy import parse_nav2
    hdr = "     2.10           N: GPS NAV DATA                         RINEX VERSION / TYPE\n                                                            END OF HEADER\n"
    f = lambda v: ("%.12E" % v).replace("E", "D").rjust(19)
    rec = " 5 15  3 17  0  0  0.0" + f(1e-5) + f(0.0) + f(0.0) + "\n" + "".join("   " + "".join(f(float(i)) for i in range(4)) + "\n" for _ in range(7))
    p = tmp_path / "n"; p.write_text(hdr + rec)
    e = parse_nav2(str(p))["G05"][0]
    assert e[0].year == 2015 and abs(e[2][0] - 1e-5) < 1e-12 and len(e[1]) == 28
