"""Bootstrap confidence intervals for the headline numbers.

Post-hoc: written after the seven declared checks had been evaluated, so it adds error bars to
numbers that were already reported. It changes none of them and is not a new test of the hypothesis.

Method: percentile bootstrap, 5000 resamples, fixed seed. The resampling unit is stated for each
number - stations for the gradient medians (13 stations, so the interval is honest but not narrow),
hours inside 17-23 UTC for the ROTI peaks at Rabat (the peak, not the median, because that is what check C1 uses).
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA, FIG, OUT = ROOT / "data", ROOT / "figures", ROOT / "results"
SEED, N = 20261130, 5000
WINDOW = (17, 23)


def pct(values):
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def boot_median(x, n=N, seed=SEED):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    draws = [np.median(rng.choice(x, x.size, replace=True)) for _ in range(n)]
    lo, hi = pct(draws)
    return float(np.median(x)), lo, hi


def boot_ratio(num, den, n=N, seed=SEED):
    """Ratio of two medians, resampling each side independently."""
    rng = np.random.default_rng(seed)
    num = np.asarray(num, float); den = np.asarray(den, float)
    num, den = num[~np.isnan(num)], den[~np.isnan(den)]
    draws = []
    for _ in range(n):
        a = np.median(rng.choice(num, num.size, replace=True))
        b = np.median(rng.choice(den, den.size, replace=True))
        if b:
            draws.append(a / b)
    lo, hi = pct(draws)
    return float(np.median(num) / np.median(den)), lo, hi


def boot_max(x, n=N, seed=SEED):
    """Peak (maximum) with a bootstrap interval - the statistic check C1 uses."""
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    draws = [np.max(rng.choice(x, x.size, replace=True)) for _ in range(n)]
    lo, hi = pct(draws)
    return float(np.max(x)), lo, hi


def boot_ratio_max(num, den, n=N, seed=SEED):
    """Ratio of two peaks, resampling each side independently."""
    rng = np.random.default_rng(seed)
    num = np.asarray(num, float); den = np.asarray(den, float)
    num, den = num[~np.isnan(num)], den[~np.isnan(den)]
    draws = []
    for _ in range(n):
        a = np.max(rng.choice(num, num.size, replace=True))
        b = np.max(rng.choice(den, den.size, replace=True))
        if b:
            draws.append(a / b)
    lo, hi = pct(draws)
    return float(np.max(num) / np.max(den)), lo, hi


def main():
    grad = pd.read_csv(FIG / "gradient_summary.csv")
    may = grad[grad.event == "may2024"]
    quiet = boot_median(may.grad_quiet_med)
    storm = boot_median(may.grad_storm_med)
    ratio = boot_ratio(may.grad_storm_med, may.grad_quiet_med)

    roti = pd.concat(pd.read_csv(f) for f in glob.glob(str(DATA / "roti_*.csv")))
    roti = roti.drop_duplicates(["station", "year", "doy", "hour"])
    rab = roti[(roti.station == "RABT") & (roti.year == 2024) & roti.hour.between(*WINDOW)]
    storm_peak = boot_max(rab[rab.doy == 131].roti)
    quiet_peak = boot_max(rab[rab.doy.isin([128, 129, 130])].roti)
    c1 = boot_ratio_max(rab[rab.doy == 131].roti, rab[rab.doy.isin([128, 129, 130])].roti)

    per_station = []
    for (event, station), g in grad.groupby(["event", "station"]):
        q, s = g.grad_quiet_med.iloc[0], g.grad_storm_med.iloc[0]
        per_station.append(dict(event=event, station=station,
                                ratio=round(float(s / q), 2) if q else None))

    doc = dict(
        note=("Post-hoc addition, written after the seven declared checks were evaluated. Percentile "
              f"bootstrap, {N} resamples, seed {SEED}. Unit: stations for the gradient medians and their "
              "ratio (13 stations); hours inside 17-23 UTC for the Rabat ROTI peaks."),
        gradient=dict(
            median_quiet_mm_per_km=dict(point=round(quiet[0], 2), lo=round(quiet[1], 2), hi=round(quiet[2], 2)),
            median_storm_mm_per_km=dict(point=round(storm[0], 2), lo=round(storm[1], 2), hi=round(storm[2], 2)),
            storm_over_quiet=dict(point=round(ratio[0], 2), lo=round(ratio[1], 2), hi=round(ratio[2], 2)),
        ),
        roti_rabat=dict(
            storm_peak=dict(point=round(storm_peak[0], 3), lo=round(storm_peak[1], 3), hi=round(storm_peak[2], 3)),
            quiet_peak=dict(point=round(quiet_peak[0], 3), lo=round(quiet_peak[1], 3), hi=round(quiet_peak[2], 3)),
            ratio=dict(point=round(c1[0], 1), lo=round(c1[1], 1), hi=round(c1[2], 1)),
        ),
        per_station_ratio=per_station,
    )
    OUT.mkdir(exist_ok=True)
    (OUT / "uncertainty.json").write_text(json.dumps(doc, indent=1) + "\n")

    g, r = doc["gradient"], doc["roti_rabat"]
    md = [
        "# Uncertainty on the headline numbers", "",
        doc["note"], "",
        "| number | value | 95% interval |", "| --- | --- | --- |",
        f"| median evening gradient, quiet days (mm/km) | {g['median_quiet_mm_per_km']['point']} | "
        f"{g['median_quiet_mm_per_km']['lo']} to {g['median_quiet_mm_per_km']['hi']} |",
        f"| median evening gradient, storm evenings (mm/km) | {g['median_storm_mm_per_km']['point']} | "
        f"{g['median_storm_mm_per_km']['lo']} to {g['median_storm_mm_per_km']['hi']} |",
        f"| storm over quiet gradient | {g['storm_over_quiet']['point']} | "
        f"{g['storm_over_quiet']['lo']} to {g['storm_over_quiet']['hi']} |",
        f"| Rabat ROTI storm peak (TECU/min) | {r['storm_peak']['point']} | "
        f"{r['storm_peak']['lo']} to {r['storm_peak']['hi']} |",
        f"| Rabat ROTI quiet peak (TECU/min) | {r['quiet_peak']['point']} | "
        f"{r['quiet_peak']['lo']} to {r['quiet_peak']['hi']} |",
        f"| Rabat ROTI storm over quiet (check C1) | {r['ratio']['point']} | "
        f"{r['ratio']['lo']} to {r['ratio']['hi']} |", "",
        "The gradient intervals are wide because there are only thirteen stations and they are resampled",
        "as the unit. The Rabat intervals come from the hours inside the evening window on one storm day",
        "and three quiet days, so they describe that evening, not how the station behaves in another storm.",
        "",
        "For a peak the bootstrap interval is one-sided by construction: a resampled maximum can never",
        "exceed the largest value actually observed, so only the lower end carries information.",
        "",
    ]
    (OUT / "uncertainty.md").write_text("\n".join(md))
    print(json.dumps(g, indent=1)); print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
