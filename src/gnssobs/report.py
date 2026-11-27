"""Figure + table: storm (DOY 131) vs quiet (127-129) ROTI by station, ordered by latitude."""
import glob, sys
import pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
LAT = {"ISTA": 41.1, "NICO": 35.1, "BSHM": 32.8, "RABT": 34.0, "ADIS": 9.0, "DJIG": 11.6, "MBAR": -0.6, "MAL2": -3.0, "NKLG": 0.4, "HRAO": -25.9, "YEBE": 40.5, "TUC2": 35.5, "ASGA": 34.9}
def run(data="data", out="figures"):
    import os; os.makedirs(out, exist_ok=True)
    r = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/roti_*.csv"))
    q = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/quality_*.csv"))
    n = r[r.doy.isin([128, 129, 130, 131])].groupby("station").doy.nunique()
    sts = sorted([s for s in r.station.unique() if n.get(s, 0) >= 3 and 131 in set(r[r.station == s].doy)], key=lambda s: -LAT.get(s, 0))
    fig, ax = plt.subplots(4, 4, figsize=(17, 13)); ax = ax.ravel()
    rows = []
    for a, s in zip(ax, sts):
        g = r[r.station == s]; quiet = g[g.doy.isin([128, 129, 130])].pivot(index="hour", columns="doy", values="roti")
        st = g[g.doy == 131].set_index("hour").roti
        a.fill_between(quiet.index, quiet.min(axis=1), quiet.max(axis=1), color="grey", alpha=.3, label="quiet 7-9 May")
        a.plot(st.index, st.values, "r", lw=2, label="10 May (storm)")
        a.set_title(f"{s} ({LAT.get(s,'?')}°N)"); a.set_xlabel("UTC hour"); a.set_ylabel("ROTI TECU/min, el>30°")
        rows.append({"station": s, "lat": LAT.get(s), "quiet_mean": quiet.mean().mean(), "storm_mean": st.mean(),
                     "quiet_peak": quiet.max().mean(), "storm_peak": st.max()})
    ax[0].legend(); [a.axis("off") for a in ax[len(sts):]]; plt.tight_layout(); plt.savefig(f"{out}/storm_vs_quiet.png", dpi=110)
    pd.DataFrame(rows).round(3).to_csv(f"{out}/storm_summary.csv", index=False)
    qq = q.groupby("station")[["mp1_rms_m", "snr_l1_mean_dbhz", "slips_day", "completeness"]].mean().round(3)
    qq.to_csv(f"{out}/quality_table.csv"); return pd.DataFrame(rows).round(3), qq
if __name__ == "__main__":
    a, b = run(); print(a.to_string()); print(b.to_string())

def multi_figure(data="data", out="figures"):
    import os; os.makedirs(out, exist_ok=True)
    m = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/rotimulti_*.csv")).drop_duplicates(["station","doy","system","hour"])
    names = {"G": "GPS", "E": "Galileo", "C": "BeiDou (no GEO)"}; col = {"G": "tab:blue", "E": "tab:green", "C": "tab:red"}
    sts = [s for s in ["YEBE", "RABT", "MBAR"] if s in set(m.station)]
    fig, ax = plt.subplots(2, len(sts), figsize=(5.5 * len(sts), 7), squeeze=False)
    for j, s in enumerate(sts):
        for i, (doy, lab) in enumerate([(131, "10 May 2024 (storm)"), (129, "8 May 2024 (quiet, Kp<=2)")]):
            for sy in "GEC":
                g = m[(m.station == s) & (m.doy == doy) & (m.system == sy)]
                ax[i, j].plot(g.hour, g.roti, color=col[sy], label=names[sy])
            ax[i, j].set_title(f"{s} {lab}"); ax[i, j].set_xlabel("UTC hour"); ax[i, j].set_ylabel("ROTI TECU/min, el>30°")
    ax[0, 0].legend(); plt.tight_layout(); plt.savefig(f"{out}/multi_constellation.png", dpi=110)
    m = m[m.doy != 127]  # 6 May was partly disturbed (Kp 5.3): excluded from the table
    t = m[m.hour.between(17, 23)].groupby(["station", "doy", "system"]).roti.max().unstack().round(2)
    t.to_csv(f"{out}/multi_constellation_peaks.csv"); return t

def october_figure(data="data", out="figures"):
    import os; os.makedirs(out, exist_ok=True)
    r = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/roti_*.csv"))
    sts = ["YEBE", "RABT", "MBAR", "HRAO"]; quiet_d = [276, 277, 279]
    fig, ax = plt.subplots(1, 4, figsize=(17, 4)); rows = []
    for a, s in zip(ax, sts):
        g = r[r.station == s]; q = g[g.doy.isin(quiet_d)].pivot(index="hour", columns="doy", values="roti")
        a.fill_between(q.index, q.min(axis=1), q.max(axis=1), color="grey", alpha=.3, label="quiet 2, 3, 5 Oct (Kp<=3)")
        for doy, c, lab in [(284, "r", "10 Oct (storm)"), (285, "b", "11 Oct")]:
            x = g[g.doy == doy].set_index("hour").roti; a.plot(x.index, x.values, c, label=lab)
            rows.append({"station": s, "doy": doy, "peak": x.max(), "quiet_peak_mean": q.max().mean()})
        a.set_title(f"{s} ({LAT[s]}°N) Oct 2024"); a.set_xlabel("UTC hour"); a.set_ylabel("ROTI TECU/min, el>30°")
    ax[0].legend(); plt.tight_layout(); plt.savefig(f"{out}/october_storm.png", dpi=110)
    t = pd.DataFrame(rows).round(2); t.to_csv(f"{out}/october_summary.csv", index=False); return t

def kp_panel(data="data", out="figures", days=(128, 129, 130, 131), stations=("YEBE", "RABT", "MBAR"), kp_json="data/indices/kp_may.json"):
    import json, os; os.makedirs(out, exist_ok=True)
    j = json.load(open(kp_json)); kp = pd.Series(j["Kp"], index=pd.to_datetime(j["datetime"]).tz_localize(None))
    r = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/roti_*.csv"))
    fig, ax = plt.subplots(len(stations) + 1, 1, figsize=(12, 9), sharex=True)
    t0 = pd.Timestamp("2024-01-01")
    for a, s in zip(ax[1:], stations):
        g = r[(r.station == s) & r.doy.isin(days)].copy()
        g["t"] = g.apply(lambda x: t0 + pd.Timedelta(days=int(x.doy) - 1, hours=int(x.hour)), axis=1)
        a.plot(g.t, g.roti, "k"); a.set_ylabel(f"{s} ROTI"); a.grid(alpha=.3)
    k = kp[(kp.index >= t0 + pd.Timedelta(days=min(days) - 1)) & (kp.index < t0 + pd.Timedelta(days=max(days)))]
    ax[0].step(k.index, k.values, where="post", color="tab:red"); ax[0].set_ylabel("Kp"); ax[0].axhline(5, ls="--", color="grey"); ax[0].grid(alpha=.3)
    ax[0].set_title("Kp (GFZ) and hourly GPS ROTI (el>30) around the May 2024 storm, 7-10 May UTC")
    plt.tight_layout(); plt.savefig(f"{out}/kp_vs_roti.png", dpi=110)

def spp_figure(data="data", out="figures"):
    import os; os.makedirs(out, exist_ok=True)
    s = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/spp_*.csv")); r = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/roti_*.csv"))
    sts = [x for x in ["YEBE", "RABT", "MBAR"] if x in set(s.station)]
    fig, ax = plt.subplots(3, len(sts), figsize=(5.2 * len(sts), 9), squeeze=False); rows = []
    for j, st in enumerate(sts):
        for doy, c, lab in [(129, "tab:blue", "8 May (quiet)"), (131, "tab:red", "10 May (storm)")]:
            g = s[(s.station == st) & (s.doy == doy)]; rr = r[(r.station == st) & (r.doy == doy)]
            a = g[g.sol == "if"]; b = g[g.sol == "sf"]
            ax[0, j].plot(rr.hour, rr.roti, c=c, label=lab); ax[1, j].plot(a.hour, a.h3_rms, c=c); ax[2, j].plot(b.hour, b.u_mean, c=c)
            late = a[a.hour.between(17, 23)]
            rows.append({"station": st, "day": lab, "if_3d_rms_17_23UTC_m": late.h3_rms.mean(), "sf_up_bias_17_23UTC_m": b[b.hour.between(17, 23)].u_mean.mean(), "peak_roti": rr.roti.max()})
        ax[0, j].set_title(st); ax[0, j].set_ylabel("ROTI"); ax[1, j].set_ylabel("iono-free SPP 3D RMS (m)"); ax[2, j].set_ylabel("single-freq SPP Up error (m)\n(no iono model)"); ax[2, j].set_xlabel("UTC hour")
    ax[0, 0].legend(); plt.tight_layout(); plt.savefig(f"{out}/spp_vs_roti.png", dpi=110)
    t = pd.DataFrame(rows).round(2); t.to_csv(f"{out}/spp_summary.csv", index=False); return t


STN = {"ISTA": (41.1, 29.0), "YEBE": (40.5, -3.1), "TUC2": (35.5, 24.1), "NICO": (35.1, 33.4), "ASGA": (34.9, 33.4), "RABT": (34.0, -6.9),
       "BSHM": (32.8, 35.0), "DJIG": (11.5, 43.2), "ADIS": (9.0, 38.8), "NKLG": (0.4, 9.7), "MBAR": (-0.6, 30.7), "MAL2": (-3.0, 40.2), "HRAO": (-25.9, 27.7)}

def ionex_check(data="data", out="figures", quiet=(128, 129, 130), storm=131, year=2024, tag="may"):
    """Compare CODE GIM VTEC (background TEC) with ROTI (irregularities) at the stations, storm vs quiet, 17-23 UTC."""
    import os; from gnssobs.ionex import station_series; os.makedirs(out, exist_ok=True)
    r = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/roti_*.csv")).drop_duplicates(["station", "doy", "hour"])
    rows = []; ser = {}
    for s, (la, lo) in STN.items():
        if s not in set(r.station): continue
        def tec(d):
            f = f"{data}/ionex/COD0OPSFIN_{year}{d:03d}0000_01D_01H_GIM.INX.gz"
            return pd.Series({int(h): v for h, v in station_series(f, la, lo) if h < 24})
        try: tq = pd.concat([tec(d) for d in quiet], axis=1).mean(axis=1); ts_ = tec(storm)
        except FileNotFoundError: continue
        ser[s] = (tq, ts_)
        rq = r[(r.station == s) & r.doy.isin(quiet) & r.hour.between(17, 23)].groupby("doy").roti.max().mean()
        rs = r[(r.station == s) & (r.doy == storm) & r.hour.between(17, 23)].roti.max()
        rows.append(dict(station=s, lat=la, vtec_quiet_17_23=tq.loc[17:23].mean(), vtec_storm_17_23=ts_.loc[17:23].mean(), roti_peak_quiet=rq, roti_peak_storm=rs))
    t = pd.DataFrame(rows).dropna().round(2); t["vtec_change_pct"] = ((t.vtec_storm_17_23 / t.vtec_quiet_17_23 - 1) * 100).round(0)
    t.to_csv(f"{out}/ionex_{tag}.csv", index=False)
    sel = [s for s in ["YEBE", "RABT", "MBAR", "HRAO"] if s in ser]
    fig, ax = plt.subplots(1, len(sel) + 1, figsize=(4.2 * (len(sel) + 1), 3.8))
    for a, s in zip(ax, sel):
        a.plot(ser[s][0].index, ser[s][0].values, color="grey", label="quiet mean"); a.plot(ser[s][1].index, ser[s][1].values, "r", label="storm day")
        a.set_title(f"{s}: CODE GIM VTEC"); a.set_xlabel("UTC hour"); a.set_ylabel("VTEC (TECU)"); a.grid(alpha=.3)
    ax[0].legend()
    a = ax[-1]; a.scatter(t.vtec_change_pct, t.roti_peak_storm - t.roti_peak_quiet, c="k")
    for _, x in t.iterrows(): a.annotate(x.station, (x.vtec_change_pct, x.roti_peak_storm - x.roti_peak_quiet), fontsize=7)
    a.set_xlabel("GIM VTEC change, storm vs quiet, 17-23 UTC (%)"); a.set_ylabel("change in peak ROTI"); a.grid(alpha=.3); a.set_title("VTEC change vs ROTI change")
    plt.tight_layout(); plt.savefig(f"{out}/ionex_{tag}.png", dpi=110); return t


def august_figure(data="data", out="figures", quiet=(221, 222, 223), storm=225, sts=("YEBE", "RABT", "TUC2", "NICO", "MBAR", "HRAO")):
    """12 Aug 2024 (Kp 8): storm-day hourly GPS ROTI against the range of three quiet days (8-10 Aug, Kp<=2.7)."""
    r = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/roti_*.csv")).drop_duplicates(["station", "doy", "hour"])
    fig, ax = plt.subplots(2, 3, figsize=(14, 6.5)); rows = []
    for a, s in zip(ax.ravel(), sts):
        q = r[(r.station == s) & r.doy.isin(quiet)].pivot(index="hour", columns="doy", values="roti"); g = r[(r.station == s) & (r.doy == storm)].set_index("hour").roti
        a.fill_between(q.index, q.min(axis=1), q.max(axis=1), color="lightgrey"); a.plot(g.index, g.values, "r"); a.set_title(f"{s}  12 Aug 2024 vs 8-10 Aug"); a.set_xlabel("UTC hour"); a.set_ylabel("ROTI TECU/min"); a.grid(alpha=.3)
        rows.append(dict(station=s, quiet_peak=q.max().mean(), storm_peak=g.max(), storm_peak_hour=int(g.idxmax()), quiet_peak_17_23=q.loc[17:23].max().mean(), storm_peak_17_23=g.loc[17:23].max()))
    plt.tight_layout(); plt.savefig(f"{out}/august_storm.png", dpi=110)
    t = pd.DataFrame(rows).round(2); t.to_csv(f"{out}/august_summary.csv", index=False); return t


def event_figure(quiet, storm, sts, tag, label, data="data", out="figures"):
    """Generic storm-vs-quiet hourly GPS ROTI panel (storm day red, quiet range grey) plus summary CSV."""
    r = pd.concat(pd.read_csv(f) for f in glob.glob(f"{data}/roti_*.csv")).drop_duplicates(["station", "doy", "hour"])
    r = r[r.station.isin(sts)]
    if "year" in r: yr = r.year.mode()[0]
    fig, ax = plt.subplots(2, 3, figsize=(14, 6.5)); rows = []
    for a, s in zip(ax.ravel(), sts):
        q = r[(r.station == s) & r.doy.isin(quiet) & (r.year == yr)].pivot(index="hour", columns="doy", values="roti"); g = r[(r.station == s) & (r.doy == storm) & (r.year == yr)].set_index("hour").roti
        a.fill_between(q.index, q.min(axis=1), q.max(axis=1), color="lightgrey"); a.plot(g.index, g.values, "r"); a.set_title(f"{s}  {label}"); a.set_xlabel("UTC hour"); a.set_ylabel("ROTI TECU/min"); a.grid(alpha=.3)
        rows.append(dict(station=s, quiet_peak=q.max().mean(), storm_peak=g.max(), storm_peak_hour=int(g.idxmax()), quiet_peak_12_23=q.loc[12:23].max().mean(), storm_peak_12_23=g.loc[12:23].max()))
    plt.tight_layout(); plt.savefig(f"{out}/{tag}_storm.png", dpi=110)
    t = pd.DataFrame(rows).round(2); t.to_csv(f"{out}/{tag}_summary.csv", index=False); return t
