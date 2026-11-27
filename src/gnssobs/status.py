"""Latest-day Egypt-region ionosphere status: python -m gnssobs.status --out docs
Picks the newest day available on the open mirror (about 1 day latency), computes ROTI (el>30, GPS) for a small station set
and writes status.json + status.html. Levels use simple fixed thresholds on the peak hourly ROTI (a project convention, not a standard):
quiet < 0.20, elevated 0.20-0.50, strong > 0.50 TECU/min."""
import argparse, datetime as dt, json, urllib.request
from pathlib import Path
import pandas as pd
from . import fetch, pipeline

STATIONS = ["NICO00CYP", "BSHM00ISR", "TUC200GRC", "ASGA00CYP", "YEBE00ESP"]

def level(peak):
    return "strong" if peak > 0.5 else "elevated" if peak > 0.2 else "quiet"

def newest_day(today=None):
    today = today or dt.datetime.utcnow().date()
    for back in range(1, 6):
        d = today - dt.timedelta(days=back)
        doy = d.timetuple().tm_yday
        try:
            urllib.request.urlopen(urllib.request.Request(fetch.nav_url(d.year, doy), method="HEAD"), timeout=30)
            return d
        except Exception:
            continue
    raise RuntimeError("no recent day on mirror")

def run(out="docs", stations=STATIONS, data="data_status"):
    d = newest_day(); doy = d.timetuple().tm_yday; rows = []
    for s in stations:
        try:
            p = pipeline.process(s, d.year, doy, Path(data))
            t = pd.read_csv(p); rows.append({"station": s[:4], "peak_roti": round(float(t.roti.max()), 3),
                "peak_hour_utc": int(t.loc[t.roti.idxmax(), "hour"]), "level": level(float(t.roti.max()))})
        except Exception as e:
            rows.append({"station": s[:4], "error": str(e)[:80]})
    res = {"date": d.isoformat(), "doy": doy, "generated_utc": dt.datetime.utcnow().isoformat(timespec="seconds"), "stations": rows,
           "note": "GPS ROTI, elevation > 30 deg, 30 s data. Levels are indicative project thresholds, not a standard. No Kp comparison in this view."}
    Path(out).mkdir(exist_ok=True); json.dump(res, open(f"{out}/status.json", "w"), indent=1)
    tr = "".join(f"<tr><td>{r['station']}</td><td>{r.get('peak_roti','-')}</td><td>{r.get('peak_hour_utc','-')}</td><td>{r.get('level', r.get('error'))}</td></tr>" for r in rows)
    open(f"{out}/status.html", "w").write(f"<!doctype html><meta charset='utf-8'><title>Ionosphere status</title><body style='font-family:sans-serif;max-width:700px;margin:20px auto'><h2>Eastern Mediterranean ionosphere status, {res['date']}</h2><table border=0 cellpadding=6><tr><th>station</th><th>peak ROTI (TECU/min)</th><th>peak hour (UTC)</th><th>level</th></tr>{tr}</table><p style='font-size:13px;color:#555'>{res['note']} Generated {res['generated_utc']} UTC.</p></body>")
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="docs"); a = ap.parse_args(); print(json.dumps(run(a.out), indent=1))
