"""Multi-constellation ROTI: GPS (L1/L2), Galileo (E1/E5a), BeiDou (B1I/B2I, GEO excluded).
python -m gnssobs.multi --stations RABT00MAR --doys 131 --out data"""
import argparse, re
from pathlib import Path
import numpy as np, pandas as pd
from . import metrics, fetch
from .ephemeris import parse_nav, sat_ecef, elevation_deg

SYSTEMS = {  # system letter: (l1 codes, l2 codes, f1, f2); per satellite the signal with most epochs is used
    "G": (("L1C",), ("L2W", "L2X"), 1575.42e6, 1227.60e6),
    "E": (("L1X", "L1C"), ("L5X", "L5Q"), 1575.42e6, 1176.45e6),
    "C": (("L2I",), ("L7I", "L7Z", "L7D"), 1561.098e6, 1207.14e6),
}
BDS_GEO = {f"C{n:02d}" for n in list(range(1, 6)) + list(range(59, 64))}

def _pick(o, codes):
    """Per satellite, the signal (from `codes`) with the most epochs; returns DataFrame or None."""
    fr = {c: o[c].to_pandas() for c in codes if c in o and o[c].notnull().sum() > 0}
    if not fr: return None
    svs = sorted({sv for f in fr.values() for sv in f.columns})
    return pd.concat({sv: max((f for f in fr.values() if sv in f), key=lambda f: f[sv].notnull().sum())[sv] for sv in svs}, axis=1)

def _nav_path(raw: Path, year, doy):
    nav = raw / f"BRDC00IGS_R_{year}{doy:03d}0000_01D_MN.rnx"
    if not nav.exists():
        import gzip, shutil
        gz = fetch.download(fetch.nav_url(year, doy), raw / (nav.name + ".gz"))
        with gzip.open(gz, "rb") as a, open(nav, "wb") as b: shutil.copyfileobj(a, b)
    return nav

def process(station9, year, doy, out: Path, min_elev=30.0):
    res = out / f"rotimulti_{station9[:4]}_{year}{doy:03d}.csv"
    if res.exists(): return res
    raw = out / "raw"; rnx = raw / f"{station9}_R_{year}{doy:03d}0000_01D_30S_MO.rnx"
    if not rnx.exists():
        fetch.to_rinex(fetch.download(fetch.obs_url(station9, year, doy), raw / (rnx.stem + ".crx.gz")))
    import georinex as gr
    head = open(rnx).read(30000)
    m_ = re.search(r"^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+).*APPROX POSITION XYZ", head, re.M)
    rec = np.array([float(m_.group(i)) for i in (1, 2, 3)]); nav = _nav_path(raw, year, doy)
    rows = []
    for sysl, (c1, c2s, f1, f2) in SYSTEMS.items():
        try:
            o = gr.load(rnx, use=sysl, meas=[*c1, *c2s])
        except Exception as e:
            print(sysl, "load failed", str(e)[:80]); continue
        l1, l2 = _pick(o, c1), _pick(o, c2s)
        if l1 is None or l2 is None: continue
        l4 = metrics.geometry_free(l1, l2, f1, f2)
        if sysl == "C": l4 = l4.drop(columns=[c for c in l4.columns if c in BDS_GEO])
        r = metrics.roti(l4, K=metrics.k_factor(f1, f2)); eph = parse_nav(nav, sysl)
        times = l4.index[::10]; el = pd.DataFrame(index=times, columns=l4.columns, dtype=float)
        for sv in l4.columns:
            if sv not in eph: continue
            for t in times:
                e = min(eph[sv], key=lambda x: abs((x[0] - t).total_seconds()))
                el.loc[t, sv] = elevation_deg(rec, sat_ecef(e, t, sysl))
        el = el.reindex(l4.index).interpolate(limit=12)
        h = r.where(el > min_elev).stack().groupby(level=0).mean().resample("1h").mean()
        for t, v in h.items():
            rows.append({"station": station9[:4], "year": year, "doy": doy, "system": sysl, "hour": t.hour, "roti": v})
    res.parent.mkdir(parents=True, exist_ok=True); pd.DataFrame(rows).to_csv(res, index=False); return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--stations", nargs="+", required=True)
    ap.add_argument("--year", type=int, default=2024); ap.add_argument("--doys", nargs="+", type=int, required=True)
    ap.add_argument("--out", default="data"); a = ap.parse_args()
    for s in a.stations:
        for d in a.doys: print(process(s, a.year, d, Path(a.out)), flush=True)

if __name__ == "__main__":
    main()
