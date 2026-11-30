"""Horizontal gradient of the background ionosphere from CODE global maps, expressed as a
positioning error.

A horizontal gradient in vertical TEC gives two nearby receivers different delays. One TECU is
0.1624 m of range at L1, so 1 TECU per 100 km is about 1.6 mm/km of unmodelled baseline error.
The maps are smooth (1 h, 2.5 by 5 degrees), so these numbers describe the background field and
are a lower bound on the small-scale gradients that matter for relative positioning.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .ionex import read_ionex, vtec_at
from .metrics import F1

TECU_TO_M_L1 = 40.3e16 / F1 ** 2      # metres of L1 range delay per TECU
KM_PER_DEG = 111.195                   # mean meridional degree length


def gradient_at(lats, lons, grid, lat, lon, dlat=2.5, dlon=5.0):
    """Gradient magnitude at (lat, lon) in TECU/km and mm/km, from central differences."""
    def v(la, lo):
        return vtec_at(lats, lons, grid, la, lo)

    dv_dlat = (v(lat + dlat, lon) - v(lat - dlat, lon)) / (2.0 * dlat)          # TECU/deg
    dv_dlon = (v(lat, lon + dlon) - v(lat, lon - dlon)) / (2.0 * dlon)          # TECU/deg
    g_north = dv_dlat / KM_PER_DEG
    g_east = dv_dlon / (KM_PER_DEG * max(np.cos(np.radians(lat)), 0.1))
    tecu_per_km = float(np.hypot(g_north, g_east))
    return tecu_per_km, tecu_per_km * TECU_TO_M_L1 * 1000.0


def station_series(path, lat, lon):
    """Hourly VTEC and gradient at one station for one day of maps."""
    lats, lons, maps = read_ionex(path)
    rows = []
    for hour, grid in maps:
        tecu_km, mm_km = gradient_at(lats, lons, grid, lat, lon)
        rows.append(dict(hour=int(hour), vtec=float(vtec_at(lats, lons, grid, lat, lon)),
                         grad_tecu_per_km=tecu_km, grad_mm_per_km=mm_km))
    return pd.DataFrame(rows)


def run(data="data", out="figures", stations=None, window=(17, 23)):
    """Per-station gradient for every storm and quiet day with maps on disk; writes CSV + summary."""
    import os
    from .report import STN
    os.makedirs(out, exist_ok=True)
    stations = stations or list(STN)
    events = {"may2024": (2024, [128, 129, 130], [131]),
              "aug2024": (2024, [221, 222, 223], [225]),
              "oct2024": (2024, [276, 277, 279], [284])}
    frames, rows = [], []
    for tag, (year, quiet, storm) in events.items():
        for stn, (lat, lon) in STN.items():
            if stations and stn not in stations:
                continue
            series = {}
            for doy in quiet + storm:
                f = f"{data}/ionex/COD0OPSFIN_{year}{doy:03d}0000_01D_01H_GIM.INX.gz"
                if not os.path.exists(f):
                    continue
                df = station_series(f, lat, lon)
                df["station"], df["year"], df["doy"], df["event"] = stn, year, doy, tag
                series[doy] = df
                frames.append(df)
            if not series or not all(d in series for d in storm):
                continue
            q = pd.concat([series[d] for d in quiet if d in series])
            s = series[storm[0]]
            qw = q[q.hour.between(*window)]
            sw = s[s.hour.between(*window)]
            rows.append(dict(event=tag, station=stn, lat=lat,
                             grad_quiet_med=qw.grad_mm_per_km.median(),
                             grad_storm_med=sw.grad_mm_per_km.median(),
                             grad_quiet_max=qw.grad_mm_per_km.max(),
                             grad_storm_max=sw.grad_mm_per_km.max(),
                             ratio=(sw.grad_mm_per_km.median() / qw.grad_mm_per_km.median()
                                    if qw.grad_mm_per_km.median() > 0 else np.nan)))
    if frames:
        pd.concat(frames).to_csv(f"{data}/gradient_hourly.csv", index=False)
    t = pd.DataFrame(rows).round(3)
    t.to_csv(f"{out}/gradient_summary.csv", index=False)
    return t


def figure(out="figures", summary=None):
    """Median 17-23 UTC background gradient per station, storm day against quiet days."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = summary if summary is not None else pd.read_csv(f"{out}/gradient_summary.csv")
    labels = {"may2024": "10 May 2024 (Kp 8.7)", "aug2024": "12 Aug 2024 (Kp 8.0)",
              "oct2024": "10 Oct 2024 (Kp 8.7)"}
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for ax, (tag, g) in zip(axes, t.groupby("event", sort=False)):
        g = g.sort_values("lat", ascending=False)
        x = np.arange(len(g))
        ax.bar(x - 0.2, g.grad_quiet_med, 0.4, color="0.65", label="quiet days")
        ax.bar(x + 0.2, g.grad_storm_med, 0.4, color="#d9382f", label="storm day")
        ax.set_xticks(x); ax.set_xticklabels(g.station, rotation=90, fontsize=8)
        ax.set_title(labels.get(tag, tag)); ax.grid(axis="y", alpha=.3)
        ax.set_xlabel("station, north to south")
    axes[0].set_ylabel("median gradient 17-23 UTC (mm/km at L1)")
    axes[0].legend(fontsize=9)
    plt.tight_layout(); plt.savefig(f"{out}/gradient_events.png", dpi=110)
    plt.savefig(f"{out}/gradient_events.svg")
    return f"{out}/gradient_events.png"


def main():
    """Build the hourly gradient table and the storm-versus-quiet figure."""
    t = run()
    figure(summary=t)
    return t


if __name__ == "__main__":
    main()
