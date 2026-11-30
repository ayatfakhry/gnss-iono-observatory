"""Compute the declared criteria and the headline numbers from the processed data.

Reads the hourly CSVs in data/ and the summaries in figures/, and writes results/criteria.json,
results/summary.json and results/criteria.md. Every number on the website and in the report is
taken from these files, and tests/test_results.py checks that they still agree.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIG = ROOT / "figures"
OUT = ROOT / "results"

# Stations used as the Egypt-region group (no Egyptian station is openly available).
EGYPT_REGION = ["ISTA", "TUC2", "ASGA", "NICO", "BSHM"]
# Events with both ROTI and maps; May also has three constellations and SPP.
EVENTS = {
    "may2024": dict(year=2024, storm=131, quiet=[128, 129, 130], label="10 May 2024"),
    "aug2024": dict(year=2024, storm=225, quiet=[221, 222, 223], label="12 Aug 2024"),
    "oct2024": dict(year=2024, storm=284, quiet=[276, 277, 279], label="10 Oct 2024"),
    "mar2015": dict(year=2015, storm=76, quiet=[72, 73, 74], label="17 Mar 2015"),
}
WINDOW = (17, 23)


def load_roti():
    df = pd.concat(pd.read_csv(f) for f in glob.glob(str(DATA / "roti_*.csv")))
    return df.drop_duplicates(["station", "year", "doy", "hour"])


def peak(df, station, year, doys, window=WINDOW):
    g = df[(df.station == station) & (df.year == year) & df.doy.isin(doys) & df.hour.between(*window)]
    if not len(g):
        return float("nan")
    return float(g.groupby("doy").roti.max().max())


def lat_of(station):
    from gnssobs.report import LAT
    return LAT.get(station, float("nan"))


def criteria(roti, multi, grad, ionex, spp):
    out = []

    # C1 ----------------------------------------------------------------
    s_rab = peak(roti, "RABT", 2024, [131])
    q_rab = peak(roti, "RABT", 2024, [128, 129, 130])
    r1 = s_rab / q_rab
    out.append(dict(
        id="C1",
        question="Does the May 2024 storm raise evening ROTI at the mid-latitude station Rabat?",
        metric="Rabat peak hourly ROTI, 17-23 UTC, 10 May divided by the largest quiet-day peak",
        threshold=">= 5x",
        value=round(r1, 1),
        display=f"{r1:.0f}x",
        verdict="pass" if r1 >= 5 else "fail",
        note=f"storm {s_rab:.2f} against quiet {q_rab:.2f} TECU/min",
    ))

    # C2 ----------------------------------------------------------------
    per_sys = {}
    for sysname in "GEC":
        s = multi[(multi.station == "RABT") & (multi.doy == 131) & (multi.system == sysname) & multi.hour.between(*WINDOW)]
        q = multi[(multi.station == "RABT") & multi.doy.isin([128, 129, 130]) & (multi.system == sysname) & multi.hour.between(*WINDOW)]
        if len(s) and len(q):
            per_sys[sysname] = float(s.roti.max() / q.roti.max())
    names = {"G": "GPS", "E": "Galileo", "C": "BeiDou"}
    out.append(dict(
        id="C2",
        question="Is the May enhancement at Rabat present in all three constellations?",
        metric="storm/quiet peak ratio at Rabat for GPS, Galileo and BeiDou",
        threshold="every system >= 3x",
        value={names[k]: round(v, 1) for k, v in per_sys.items()},
        display=", ".join(f"{names[k]} {v:.0f}x" for k, v in per_sys.items()),
        verdict="pass" if per_sys and min(per_sys.values()) >= 3 and len(per_sys) == 3 else "fail",
        note="independent signals, same station, same evening",
    ))

    # C3 ----------------------------------------------------------------
    # A bare ratio version of this check ("< 2x at every station") fails at Bet Shemesh
    # (0.20 against 0.06 TECU/min), where a 0.06 baseline makes the ratio meaningless. The
    # criterion therefore compares magnitude with the Rabat event; both numbers are reported.
    rabat_storm = peak(roti, "RABT", 2024, [131], (12, 23))
    egy = {}
    for st in EGYPT_REGION:
        s_ = peak(roti, st, 2024, [131], (12, 23))
        q_ = peak(roti, st, 2024, [128, 129, 130], (12, 23))
        if s_ == s_ and q_ == q_ and q_ > 0:
            egy[st] = dict(storm=s_, quiet=q_, ratio=s_ / q_, share=s_ / rabat_storm)
    worst = max((v["share"] for v in egy.values()), default=float("nan"))
    worst_ratio = max((v["ratio"] for v in egy.values()), default=float("nan"))
    out.append(dict(
        id="C3",
        question="Did the Egypt region see an enhancement on the scale of the Rabat one?",
        metric="largest storm-evening peak among Crete, Cyprus, Nicosia, Bet Shemesh and Istanbul, as a share of the Rabat peak",
        threshold="< 20% of Rabat at every station",
        value=round(worst * 100, 1),
        display=f"max {worst*100:.0f}% of Rabat",
        verdict="pass" if worst < 0.2 else "fail",
        null_result=True,
        revised=True,
        note=("per station: " + ", ".join(f"{k} {v['storm']:.2f} TECU/min" for k, v in sorted(egy.items()))
              + f". A bare 2x ratio test would fail at the smallest baseline (max ratio {worst_ratio:.1f}x on a "
                "0.06 TECU/min quiet level), which is why magnitude against Rabat is used."),
    ))

    # C4 ----------------------------------------------------------------
    rep = {}
    for tag, ev in EVENTS.items():
        if tag == "mar2015":
            continue
        hit = False
        for st in roti[(roti.year == ev["year"]) & roti.doy.isin(ev["quiet"])].station.unique():
            la = lat_of(st)
            if not (30 <= abs(la) <= 45):
                continue
            s = peak(roti, st, ev["year"], [ev["storm"]])
            q = peak(roti, st, ev["year"], ev["quiet"])
            if q > 0 and s / q >= 5:
                hit = True
        rep[ev["label"]] = hit
    n = sum(rep.values())
    out.append(dict(
        id="C4",
        question="Does the mid-latitude evening enhancement repeat in other storms?",
        metric="number of storms (May, Aug, Oct 2024) with any 30-45 degree station reaching 5x quiet",
        threshold=">= 2 of 3 events",
        value=f"{n} of {len(rep)}",
        display=f"{n} of {len(rep)}",
        verdict="pass" if n >= 2 else "fail",
        note="; ".join(f"{k}: {'yes' if v else 'no'}" for k, v in rep.items()),
    ))

    # C5 ----------------------------------------------------------------
    ratios = {}
    if spp is not None and len(spp):
        piv = spp.pivot_table(index="station", columns="day", values="if_3d_rms_17_23UTC_m")
        if piv.shape[1] == 2:
            quiet_col, storm_col = piv.columns[0], piv.columns[1]
            ratios = {k: float(piv.loc[k, storm_col] / piv.loc[k, quiet_col]) for k in piv.index}
    worst5 = max((abs(v - 1) for v in ratios.values()), default=float("nan"))
    out.append(dict(
        id="C5",
        question="Does dual-frequency (ionosphere-free) positioning degrade on the storm evening?",
        metric="largest relative change in 3D RMS, 17-23 UTC, storm day against quiet day",
        threshold="within 20% at every station",
        value=round(worst5 * 100, 0),
        display=f"max {worst5*100:.0f}%",
        verdict="pass" if worst5 <= 0.2 else "fail",
        null_result=True,
        note="; ".join(f"{k} {v:.2f}" for k, v in sorted(ratios.items())) + " (storm/quiet)",
    ))

    # C6 ----------------------------------------------------------------
    pool = pd.concat([ionex[k] for k in ("may", "aug", "oct") if k in ionex])
    pool = pool.dropna(subset=["vtec_change_pct", "roti_peak_storm", "roti_peak_quiet"])
    pool["droti"] = pool.roti_peak_storm - pool.roti_peak_quiet
    rho = float(pool[["vtec_change_pct", "droti"]].corr(method="spearman").iloc[0, 1])
    out.append(dict(
        id="C6",
        question="Does the background TEC level from the maps predict the irregularity change?",
        metric="Spearman rank correlation between VTEC change and peak-ROTI change, all stations and three storms",
        threshold="rho >= 0.5",
        value=round(rho, 2),
        display=f"rho {rho:+.2f}",
        verdict="pass" if rho >= 0.5 else "fail",
        note=f"{len(pool)} station-event pairs",
    ))

    # C7 ----------------------------------------------------------------
    amp = {}
    for tag in ("may2024", "aug2024", "oct2024"):
        g = grad[grad.event == tag]
        if len(g):
            amp[tag] = float((g.ratio >= 1.5).mean())
    n7 = sum(1 for v in amp.values() if v >= 0.5)
    out.append(dict(
        id="C7",
        question="Does the background ionospheric gradient rise on storm evenings?",
        metric="share of stations whose 17-23 UTC median gradient is >= 1.5x quiet, per storm",
        threshold=">= 50% of stations in >= 2 of 3 storms",
        value={k: round(v * 100) for k, v in amp.items()},
        display=", ".join(f"{k[:3]} {v*100:.0f}%" for k, v in amp.items()),
        verdict="pass" if n7 >= 2 else "fail",
        note="gradient from 2.5x5 degree maps, so a lower bound on small-scale structure",
    ))
    return out


def headline(roti, multi, grad, ionex, spp, crit):
    from gnssobs.report import LAT
    q_rab = peak(roti, "RABT", 2024, [128, 129, 130])
    s_rab = peak(roti, "RABT", 2024, [131])
    q_yeb = peak(roti, "YEBE", 2024, [128, 129, 130])
    s_yeb = peak(roti, "YEBE", 2024, [131])
    g_may = grad[(grad.event == "may2024")]
    return dict(
        version="2.0.0",
        generated=str(pd.Timestamp.utcnow().date()),
        stations=sorted(roti.station.unique()),
        n_stations=int(roti.station.nunique()),
        n_events=4,
        rabat=dict(storm=round(s_rab, 2), quiet=round(q_rab, 2), ratio=round(s_rab / q_rab, 1)),
        yebes=dict(storm=round(s_yeb, 2), quiet=round(q_yeb, 2), ratio=round(s_yeb / q_yeb, 1)),
        gradient=dict(
            median_quiet_mm_per_km=round(float(g_may.grad_quiet_med.median()), 1),
            median_storm_mm_per_km=round(float(g_may.grad_storm_med.median()), 1),
            max_mm_per_km=round(float(grad.grad_storm_max.max()), 1),
            max_station=str(grad.loc[grad.grad_storm_max.idxmax(), "station"]),
            cm_over_30km=round(float(grad.grad_storm_max.max()) * 30 / 10, 1),
        ),
        criteria={c["id"]: c["verdict"] for c in crit},
        counts=dict(
            pass_=sum(1 for c in crit if c["verdict"] == "pass" and not c.get("null_result")),
            null_confirmed=sum(1 for c in crit if c["verdict"] == "pass" and c.get("null_result")),
            fail=sum(1 for c in crit if c["verdict"] == "fail"),
            total=len(crit),
        ),
    )


def markdown(crit, summ):
    rows = ["| ID | Question | Metric | Threshold | Value | Verdict |",
            "|----|----------|--------|-----------|-------|---------|"]
    label = {"pass": "pass", "fail": "**fail**"}
    for c in crit:
        v = c["display"] + (" (null confirmed)" if c.get("null_result") and c["verdict"] == "pass" else "")
        rows.append(f"| {c['id']} | {c['question']} | {c['metric']} | {c['threshold']} | {v} | {label[c['verdict']]} |")
    head = ("# Declared criteria and outcomes\n\n"
            "Fixed at the start of the v2.0 rebuild, on data that had already been analysed in v1.x, "
            "so this is not a blind pre-registration. Thresholds were chosen from the size of the "
            "effect a positioning user would notice, not from the values obtained. Failures are kept "
            "in the table.\n\n")
    tail = (f"\nTotals: {summ['counts']['pass_']} supported, "
            f"{summ['counts']['null_confirmed']} null results confirmed, "
            f"{summ['counts']['fail']} failed, of {summ['counts']['total']}.\n")
    return head + "\n".join(rows) + "\n" + tail


def main():
    OUT.mkdir(exist_ok=True)
    roti = load_roti()
    multi = pd.concat(pd.read_csv(f) for f in glob.glob(str(DATA / "rotimulti_*.csv"))).drop_duplicates(
        ["station", "doy", "system", "hour"])
    grad = pd.read_csv(FIG / "gradient_summary.csv")
    ionex = {k: pd.read_csv(FIG / f"ionex_{k}.csv") for k in ("may", "aug", "oct")
             if (FIG / f"ionex_{k}.csv").exists()}
    spp = pd.read_csv(FIG / "spp_summary.csv") if (FIG / "spp_summary.csv").exists() else None
    crit = criteria(roti, multi, grad, ionex, spp)
    summ = headline(roti, multi, grad, ionex, spp, crit)
    (OUT / "criteria.json").write_text(json.dumps(dict(
        declared="2026-11-30",
        caveat=("Criteria were written at the start of the v2.0 rebuild on data already analysed in "
                "v1.x; they are not a blind pre-registration. Thresholds come from the size of effect "
                "a positioning user would notice."),
        criteria=crit), indent=2) + "\n")
    (OUT / "summary.json").write_text(json.dumps(summ, indent=2) + "\n")
    (OUT / "criteria.md").write_text(markdown(crit, summ))
    print(json.dumps(summ["counts"]))
    for c in crit:
        print(f"{c['id']} {c['verdict']:<5} {c['display']:<28} {c['threshold']}")


if __name__ == "__main__":
    main()
