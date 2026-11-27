"""Per-satellite ROTI drill-down for a station-day window (artifact check)."""
import re
import numpy as np, pandas as pd
from . import metrics
from .ephemeris import parse_gps_nav, sat_ecef, elevation_deg

def per_satellite(rnx_path, nav_path, start, end):
    import georinex as gr
    head = open(rnx_path).read(30000)
    m = re.search(r"^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+).*APPROX POSITION XYZ", head, re.M)
    rec = np.array([float(m.group(i)) for i in (1, 2, 3)]); eph = parse_gps_nav(nav_path)
    o = gr.load(rnx_path, use="G", meas=["L1C", "L2W", "L2X"])
    l2 = o["L2W"] if o["L2W"].notnull().sum() > 0 else o["L2X"]
    l4 = metrics.geometry_free(o["L1C"].to_pandas(), l2.to_pandas()); r = metrics.roti(l4); sm = metrics.slip_mask(l4)
    rows = []
    for sv in l4.columns:
        x = r[sv][start:end]
        if x.notnull().sum() < 10 or sv not in eph: continue
        t = x.index[len(x) // 2]; e = min(eph[sv], key=lambda a: abs((a[0] - t).total_seconds()))
        rows.append(dict(sv=sv, roti_mean=x.mean(), roti_max=x.max(), slips=int(sm[sv][start:end].sum()),
                         elev_mid=elevation_deg(rec, sat_ecef(e, t)), n=int(x.notnull().sum())))
    return pd.DataFrame(rows).sort_values("roti_mean", ascending=False)
