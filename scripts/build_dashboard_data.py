"""Pack the precomputed CSVs into docs/data/dashboard.json for the static dashboard (no server, client-side JS)."""
import glob, json, sys, datetime as dt
from pathlib import Path
import pandas as pd
sys.path.insert(0, "src")
from gnssobs.report import STN
from gnssobs.ionex import station_series

STN = dict(STN, VILL=(40.4, -3.95), WTZR=(49.1, 12.9), MAS1=(27.8, -15.6))
EVENTS = {
    "mar2015": dict(label="17 Mar 2015 (St Patrick's storm)", year=2015, quiet=[72, 73, 74], storm=[76], kp=["kp_mar2015.json"], note="GPS ROTI only (RINEX 2 path). No TEC-map or SPP data for this event."),
    "may2024": dict(label="10 May 2024 (Kp up to 8.7)", year=2024, quiet=[128, 129, 130], storm=[131], kp=["kp_may.json"], note="13 stations. GPS, Galileo and BeiDou at Yebes, Rabat, Mbarara. SPP at three stations."),
    "aug2024": dict(label="12 Aug 2024 (Kp 8)", year=2024, quiet=[221, 222, 223], storm=[225], kp=["kp_aug.json"], note="GPS ROTI at six stations, with CODE TEC maps."),
    "oct2024": dict(label="10 Oct 2024 (Kp up to 8.7)", year=2024, quiet=[276, 277, 279], storm=[284, 285], kp=["kp_oct_early.json", "kp_oct.json"], note="Four stations. Does not reproduce the May mid-latitude result."),
}
roti = pd.concat(pd.read_csv(f) for f in glob.glob("data/roti_*.csv")).drop_duplicates(["station", "year", "doy", "hour"])
multi = pd.concat(pd.read_csv(f) for f in glob.glob("data/rotimulti_*.csv")).drop_duplicates(["station", "year", "doy", "system", "hour"])
spp = pd.concat(pd.read_csv(f) for f in glob.glob("data/spp_[A-Z]*_*.csv"))
r3 = lambda s: [None if pd.isna(x) else round(float(x), 3) for x in s]
def hours(df, col): 
    s = df.set_index("hour")[col].reindex(range(24)); return r3(s)
out = {"events": {}}
for k, ev in EVENTS.items():
    y = ev["year"]; days = ev["quiet"] + ev["storm"]
    def date(d): return (dt.date(y, 1, 1) + dt.timedelta(d - 1)).isoformat()
    kp = {}
    for fn in ev["kp"]:
        j = json.load(open(f"data/indices/{fn}")); kp.update(dict(zip(j["datetime"], j["Kp"])))
    d0 = date(min(days)); d1 = date(max(days))
    kpl = [[t, round(v, 2)] for t, v in sorted(kp.items()) if d0 <= t[:10] <= d1]
    st = {}
    for s in sorted(set(roti[(roti.year == y) & roti.doy.isin(ev["storm"])].station)):
        e = {"lat": STN.get(s, (None, None))[0], "lon": STN.get(s, (None, None))[1], "roti": {}, "multi": {}, "tec": {}, "spp": {}}
        for d in days:
            g = roti[(roti.station == s) & (roti.year == y) & (roti.doy == d)]
            if len(g): e["roti"][d] = hours(g, "roti")
            for sy in "GEC":
                m = multi[(multi.station == s) & (multi.year == y) & (multi.doy == d) & (multi.system == sy)]
                if len(m): e["multi"].setdefault(d, {})[sy] = hours(m, "roti")
            f = f"data/ionex/COD0OPSFIN_{y}{d:03d}0000_01D_01H_GIM.INX.gz"
            if y == 2024 and s in STN and Path(f).exists():
                e["tec"][d] = r3([v for h, v in station_series(f, *STN[s]) if h < 24])
            p = spp[(spp.station == s) & (spp.doy == d)] if y == 2024 else spp.iloc[0:0]
            if len(p):
                e["spp"][d] = {sol: hours(p[p.sol == sol], "h3_rms") for sol in p.sol.unique()}
        e = {a: b for a, b in e.items() if b or a in ("lat", "lon")}
        if any(int(d) in ev["storm"] for d in e.get("roti", {})) and any(int(d) in ev["quiet"] for d in e.get("roti", {})): st[s] = e
    out["events"][k] = dict(label=ev["label"], note=ev["note"], year=y, quiet=ev["quiet"], storm=ev["storm"], dates={d: date(d) for d in days}, kp=kpl, stations=st)
Path("docs/data").mkdir(parents=True, exist_ok=True)
json.dump(out, open("docs/data/dashboard.json", "w"), separators=(",", ":"))
print({k: len(v["stations"]) for k, v in out["events"].items()}, Path("docs/data/dashboard.json").stat().st_size)
