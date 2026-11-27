"""RINEX 2 pipeline for older events (2015-2017): GPS ROTI from the open BKG mirror (obs_v3 short names, BRDC rinex2 nav).
python -m gnssobs.legacy --stations vill wtzr --year 2015 --doys 72 73 74 76"""
import argparse, re, subprocess, urllib.request, shutil
from pathlib import Path
import numpy as np, pandas as pd
from . import metrics
from .ephemeris import sat_ecef, elevation_deg
BASE = "https://igs.bkg.bund.de/root_ftp/IGS"

def parse_nav2(path):
    L = open(path).read().split("\n"); i = 0
    while "END OF HEADER" not in L[i]: i += 1
    i += 1; eph = {}
    while i + 7 < len(L):
        l = L[i]
        if not l[:2].strip().isdigit(): i += 1; continue
        nums = []
        for k in range(1, 8):
            s = L[i + k]; nums += [float(s[3 + 19 * j:3 + 19 * (j + 1)].replace("D", "E") or 0) for j in range(4)]
        yy = int(l[3:5]); t = pd.Timestamp(2000 + yy if yy < 80 else 1900 + yy, int(l[6:8]), int(l[9:11]), int(l[12:14]), int(l[15:17]), int(float(l[17:22])))
        clk = [float(l[22 + 19 * j:22 + 19 * (j + 1)].replace("D", "E") or 0) for j in range(3)]
        eph.setdefault("G%02d" % int(l[:2]), []).append((t, nums, clk)); i += 8
    return eph

def _get(url, out):
    if out.exists() and out.stat().st_size: return out
    out.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r, open(out, "wb") as f: shutil.copyfileobj(r, f)
    return out

def process(st, year, doy, out=Path("data"), min_elev=30.0):
    res = out / f"roti_{st.upper()}_{year}{doy:03d}.csv"
    if res.exists(): return res
    yy = year % 100; raw = out / "raw"
    z = _get(f"{BASE}/obs_v3/{year}/{doy:03d}/{st}{doy:03d}0.{yy:02d}d.Z", raw / f"{st}{doy:03d}0.{yy:02d}d.Z")
    d = raw / f"{st}{doy:03d}0.{yy:02d}d"
    if not d.exists(): subprocess.run(f"gzip -dc {z} > {d}", shell=True, check=True)
    import hatanaka; rnx = hatanaka.decompress_on_disk(str(d)) if False else None
    o_path = raw / f"{st}{doy:03d}0.{yy:02d}o"
    if not o_path.exists(): hatanaka.decompress_on_disk(str(d))
    nz = _get(f"{BASE}/BRDC/{year}/{doy:03d}/brdc{doy:03d}0.{yy:02d}n.Z", raw / f"brdc{doy:03d}0.{yy:02d}n.Z")
    nav = raw / f"brdc{doy:03d}0.{yy:02d}n"
    if not nav.exists(): subprocess.run(f"gzip -dc {nz} > {nav}", shell=True, check=True)
    head = open(o_path).read(20000)
    m_ = re.search(r"^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+).*APPROX POSITION XYZ", head, re.M)
    rec = np.array([float(m_.group(i)) for i in (1, 2, 3)]); eph = parse_nav2(nav)
    import georinex as gr
    o = gr.load(o_path, use="G", meas=["L1", "L2", "L1C", "L2W", "L2X", "L2L", "L2C"])
    f1 = o["L1C"] if "L1C" in o else o["L1"]
    f2 = next(o[k] for k in ("L2W", "L2X", "L2L", "L2C", "L2") if k in o and o[k].notnull().sum() > 0)
    l4 = metrics.geometry_free(f1.to_pandas(), f2.to_pandas()); r = metrics.roti(l4); times = l4.index[::10]
    el = pd.DataFrame(index=times, columns=l4.columns, dtype=float)
    for sv in l4.columns:
        if sv not in eph: continue
        for t in times:
            e = min(eph[sv], key=lambda x: abs((x[0] - t).total_seconds())); el.loc[t, sv] = elevation_deg(rec, sat_ecef(e, t))
    el = el.reindex(l4.index).interpolate(limit=12)
    h = r.where(el > min_elev).stack().groupby(level=0).mean().resample("1h").mean()
    slips = metrics.slip_mask(l4).sum().sum()
    pd.DataFrame({"station": st.upper(), "year": year, "doy": doy, "hour": h.index.hour, "roti": h.values, "slips_day": int(slips), "completeness": metrics.completeness(l4)}).to_csv(res, index=False)
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--stations", nargs="+", required=True); ap.add_argument("--year", type=int, required=True); ap.add_argument("--doys", nargs="+", type=int, required=True)
    a = ap.parse_args()
    for d in a.doys:
        for s in a.stations:
            try: print(process(s, a.year, d), flush=True)
            except Exception as e: print("FAIL", s, d, repr(e)[:150], flush=True)
