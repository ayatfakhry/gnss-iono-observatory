"""Batch pipeline: python -m gnssobs.pipeline --stations NICO00CYP ADIS00ETH --year 2024 --doys 127 131 --out data"""
import argparse, re
from pathlib import Path
import numpy as np, pandas as pd
from . import fetch, metrics
from .ephemeris import parse_gps_nav, sat_ecef, elevation_deg

def process(station9, year, doy, out: Path, min_elev=30.0):
    res = out / f"roti_{station9[:4]}_{year}{doy:03d}.csv"
    if res.exists():
        return res
    raw = out / "raw"
    rnx = raw / f"{station9}_R_{year}{doy:03d}0000_01D_30S_MO.rnx"
    if not rnx.exists():
        fetch.to_rinex(fetch.download(fetch.obs_url(station9, year, doy), raw / (rnx.stem + ".crx.gz")))
    nav = raw / f"BRDC00IGS_R_{year}{doy:03d}0000_01D_MN.rnx"
    if not nav.exists():
        import gzip, shutil
        gz = fetch.download(fetch.nav_url(year, doy), raw / (nav.name + ".gz"))
        with gzip.open(gz, "rb") as a, open(nav, "wb") as b: shutil.copyfileobj(a, b)
    import georinex as gr
    head = open(rnx).read(30000)
    m_ = re.search(r"^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+).*APPROX POSITION XYZ", head, re.M)
    rec = np.array([float(m_.group(i)) for i in (1, 2, 3)])
    eph = parse_gps_nav(nav)
    o = gr.load(rnx, use="G", meas=["L1C", "L2W", "L2X", "C1C", "S1C"])
    l2 = o["L2W"] if o["L2W"].notnull().sum() > 0 else o["L2X"]
    l4 = metrics.geometry_free(o["L1C"].to_pandas(), l2.to_pandas())
    r = metrics.roti(l4)
    times = l4.index[::10]
    el = pd.DataFrame(index=times, columns=l4.columns, dtype=float)
    for sv in l4.columns:
        if sv not in eph: continue
        for t in times:
            e = min(eph[sv], key=lambda x: abs((x[0] - t).total_seconds()))
            el.loc[t, sv] = elevation_deg(rec, sat_ecef(e, t))
    el = el.reindex(l4.index).interpolate(limit=12)
    h = r.where(el > min_elev).stack().groupby(level=0).mean().resample("1h").mean()
    sm = metrics.slip_mask(l4)
    slips = sm.sum().sum()
    l2c = l2.to_pandas()
    mp = metrics.multipath_mp1(o["C1C"].to_pandas(), o["L1C"].to_pandas(), l2c, sm)
    good = el > min_elev
    q = pd.DataFrame([{"station": station9[:4], "year": year, "doy": doy,
        "mp1_rms_m": metrics.rms(mp, good), "snr_l1_mean_dbhz": float(o["S1C"].to_pandas().where(good).stack().mean()),
        "slips_day": int(slips), "completeness": metrics.completeness(l4), "n_sats": int(l4.shape[1])}])
    out.mkdir(parents=True, exist_ok=True); q.to_csv(out / f"quality_{station9[:4]}_{year}{doy:03d}.csv", index=False)
    df = pd.DataFrame({"station": station9[:4], "year": year, "doy": doy, "hour": h.index.hour, "roti": h.values,
                       "slips_day": int(slips), "completeness": metrics.completeness(l4)})
    out.mkdir(parents=True, exist_ok=True); df.to_csv(res, index=False)
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stations", nargs="+", required=True); ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--doys", nargs="+", type=int, required=True); ap.add_argument("--out", default="data")
    a = ap.parse_args()
    for s in a.stations:
        for d in a.doys:
            print(process(s, a.year, d, Path(a.out)), flush=True)

if __name__ == "__main__":
    main()
