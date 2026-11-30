"""Cross-centre check: our VTEC and gradient against ESA's global maps.

Post-hoc addition, written after the seven declared checks were evaluated. The Observatory's
gradient is computed from CODE maps, so comparing it back to CODE would be circular. This compares
the same quantity at the same station points from a different analysis centre (ESA/ESOC final
maps, 2-hourly). It measures agreement between two independent analyses of the same signals; it is
not a comparison against truth.

The ESA files are downloaded on demand from the ESA navigation office (open, no account) and cached
under data/ionex/esa/; only the numbers are written to results/.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from gnssobs.gradient import gradient_at
from gnssobs.ionex import read_ionex, vtec_at
from gnssobs.report import STN

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "results"
ESA_BASE = "https://navigation-office.esa.int/products/gnss-products/{week}/{name}"
WINDOW = (17, 23)
EVENTS = {"may2024": dict(year=2024, storm=131, quiet=[128, 129, 130])}


def gps_week(year, doy):
    d = date(year, 1, 1) + timedelta(days=doy - 1)
    return (d - date(1980, 1, 6)).days // 7


def esa_file(year, doy):
    name = f"ESA0OPSFIN_{year}{doy:03d}0000_01D_02H_GIM.INX.gz"
    local = ROOT / "build" / "esa" / name
    if local.exists():
        return local
    local.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(ESA_BASE.format(week=gps_week(year, doy), name=name), local)
    return local


def series(path, lat, lon):
    lats, lons, maps = read_ionex(str(path))
    rows = []
    for hour, grid in maps:
        tecu_km, mm_km = gradient_at(lats, lons, grid, lat, lon)
        rows.append(dict(hour=int(hour), vtec=float(vtec_at(lats, lons, grid, lat, lon)),
                         grad_mm_per_km=mm_km))
    return pd.DataFrame(rows)


def main():
    per_station = []
    ev = EVENTS["may2024"]
    for doy in ev["quiet"] + [ev["storm"]]:
        code_path = DATA / "ionex" / f"COD0OPSFIN_{ev['year']}{doy:03d}0000_01D_01H_GIM.INX.gz"
        esa_path = esa_file(ev["year"], doy)
        for stn, (lat, lon) in STN.items():
            c, e = series(code_path, lat, lon), series(esa_path, lat, lon)
            m = c.merge(e, on="hour", suffixes=("_code", "_esa"))
            m = m[m.hour.between(*WINDOW)]
            if m.empty:
                continue
            d = m.vtec_esa - m.vtec_code
            per_station.append(dict(
                station=stn, doy=doy, kind="storm" if doy == ev["storm"] else "quiet",
                vtec_code_med=round(float(m.vtec_code.median()), 2),
                vtec_esa_med=round(float(m.vtec_esa.median()), 2),
                bias=round(float(d.mean()), 2), rms=round(float(np.sqrt((d ** 2).mean())), 2),
                grad_code_med=round(float(m.grad_mm_per_km_code.median()), 3),
                grad_esa_med=round(float(m.grad_mm_per_km_esa.median()), 3),
            ))
    df = pd.DataFrame(per_station)
    allb, allr = df.bias.to_numpy(), df.rms.to_numpy()
    doc = dict(
        note=("Post-hoc addition, written after the seven declared checks were evaluated. Compares "
              "vertical TEC and the horizontal gradient at the 13 station points from CODE final maps "
              "(the input to the Observatory) against ESA/ESOC final maps, a different analysis centre. "
              "It measures cross-centre agreement, not either product against truth."),
        source="ESA final global ionosphere maps, navigation-office.esa.int, 2-hourly, no account required",
        window="17-23 UTC", event="10 May 2024 and quiet days 128-130",
        stations=len(STN), samples=len(df),
        vtec_bias_median=round(float(np.median(allb)), 2),
        vtec_bias_min=round(float(np.min(allb)), 2), vtec_bias_max=round(float(np.max(allb)), 2),
        vtec_rms_median=round(float(np.median(allr)), 2),
        vtec_rms_max=round(float(np.max(allr)), 2),
        gradient_median_ratio_esa_over_code=round(float(np.median(df.grad_esa_med / df.grad_code_med)), 2),
        per_station=per_station,
    )
    OUT.mkdir(exist_ok=True)
    (OUT / "validation.json").write_text(json.dumps(doc, indent=1) + "\n")
    md = [
        "# Cross-centre check against ESA maps", "",
        doc["note"], "",
        f"Source: {doc['source']}. Window {doc['window']}, {doc['samples']} station-days.", "",
        "| quantity | value |", "| --- | --- |",
        f"| median VTEC bias, ESA minus CODE (TECU) | {doc['vtec_bias_median']} |",
        f"| VTEC bias range across station-days (TECU) | {doc['vtec_bias_min']} to {doc['vtec_bias_max']} |",
        f"| median RMS difference in VTEC (TECU) | {doc['vtec_rms_median']} |",
        f"| largest RMS difference in VTEC (TECU) | {doc['vtec_rms_max']} |",
        f"| median ratio of gradients, ESA over CODE | {doc['gradient_median_ratio_esa_over_code']} |", "",
        "One TECU is about 16 cm of L1 range delay, so a bias of a few TECU is tens of centimetres of",
        "absolute range - larger than the gradient signal itself, which is why the gradient is compared",
        "as a ratio and the absolute VTEC is reported separately.", "",
    ]
    (OUT / "validation.md").write_text("\n".join(md))
    print(json.dumps({k: v for k, v in doc.items() if k != "per_station"}, indent=1))


if __name__ == "__main__":
    main()
