"""Build docs/report.html from figures/*.csv (docs/index.html is the hand-written landing page, docs/dashboard.html the interactive dashboard). Then: wkhtmltopdf docs/report.html report.pdf"""
import json, pandas as pd, html
f = "figures/"
storm = pd.read_csv(f + "storm_summary.csv"); qual = pd.read_csv(f + "quality_table.csv")
peaks = pd.read_csv(f + "multi_constellation_peaks.csv"); octo = pd.read_csv(f + "october_summary.csv")
def tbl(df): return df.to_html(index=False, border=0, classes="t", na_rep="–", float_format=lambda x: f"{x:.2f}")
CSS = """body{font-family:Helvetica,Arial,sans-serif;max-width:900px;margin:24px auto;padding:0 14px;color:#222;line-height:1.45}
h1{font-size:26px}h2,h3{page-break-after:avoid}h2{margin-top:30px;border-bottom:1px solid #ccc;padding-bottom:4px}img{max-width:100%;max-height:5.4in;display:block;margin:8px auto}
table.t{border-collapse:collapse;font-size:13px}table.t td,table.t th{padding:3px 9px;border-bottom:1px solid #ddd;text-align:right}
.note{background:#f4f4f0;padding:8px 12px;border-left:4px solid #999;font-size:14px}.small{font-size:13px;color:#555}"""
T_STORM = tbl(storm.rename(columns={"quiet_mean":"quiet mean","storm_mean":"storm mean","quiet_peak":"quiet peak","storm_peak":"storm peak"}))
T_PEAKS = tbl(peaks.rename(columns={"doy":"day of year","C":"BeiDou","E":"Galileo","G":"GPS"}))
T_QUAL = tbl(qual.rename(columns={"mp1_rms_m":"MP1 RMS (m)","snr_l1_mean_dbhz":"L1 SNR (dB-Hz)","slips_day":"slips/day"}))
T_SPP = tbl(pd.read_csv(f + 'spp_summary.csv').rename(columns={'if_3d_rms_17_23UTC_m':'iono-free 3D RMS 17-23 UTC (m)','sf_up_bias_17_23UTC_m':'single-freq Up bias 17-23 UTC (m)','peak_roti':'peak ROTI'}))
aug = pd.read_csv(f + 'august_summary.csv'); ion = pd.read_csv(f + 'ionex_may.csv')
T_AUG = tbl(aug.rename(columns={'quiet_peak_17_23':'quiet peak ROTI 17-23 UTC','storm_peak_17_23':'12 Aug peak ROTI 17-23 UTC','quiet_peak':'quiet daily peak','storm_peak':'12 Aug daily peak','storm_peak_hour':'12 Aug peak hour'}))
T_ION = tbl(ion.rename(columns={'vtec_quiet_17_23':'VTEC quiet','vtec_storm_17_23':'VTEC storm','roti_peak_quiet':'ROTI quiet','roti_peak_storm':'ROTI storm','vtec_change_pct':'VTEC change %'}))
mar = pd.read_csv(f + 'march2015_summary.csv'); T_MAR = tbl(mar.rename(columns={'quiet_peak_12_23':'quiet peak 12-23 UTC','storm_peak_12_23':'17 Mar peak 12-23 UTC','quiet_peak':'quiet daily peak','storm_peak':'17 Mar daily peak','storm_peak_hour':'17 Mar peak hour'}))
crit = json.load(open("results/criteria.json"))
grad = pd.read_csv(f + "gradient_summary.csv")
UNC = json.load(open("results/uncertainty.json"))
VAL = json.load(open("results/validation.json"))
CRIT_ROWS = "".join(
    f"<tr><td>{c['id']}</td><td style='text-align:left'>{html.escape(c['question'])}</td>"
    f"<td>{html.escape(c['display'])}</td><td>{'pass' if c['verdict'] == 'pass' else '<b>fail</b>'}</td></tr>"
    for c in crit["criteria"])
T_CRIT = ("<table class='t'><tr><th>ID</th><th>Check</th><th>Result</th><th>Verdict</th></tr>"
          + CRIT_ROWS + "</table>")
gsum = (grad.groupby("event")[["grad_quiet_med", "grad_storm_med", "grad_storm_max"]]
        .median().round(1).reindex(["may2024", "aug2024", "oct2024"]))
gsum.index = ["May 2024", "August 2024", "October 2024"]
T_GRAD = tbl(gsum.reset_index().rename(columns={"index": "event", "grad_quiet_med": "quiet median (mm/km)",
                                                "grad_storm_med": "storm median (mm/km)",
                                                "grad_storm_max": "storm maximum (mm/km)"}))
T_OCT = tbl(octo.rename(columns={"doy":"day of year","peak":"peak ROTI","quiet_peak_mean":"quiet-day peak (mean)"}))
BODY = f"""
<h1>GNSS Ionosphere &amp; Positioning Quality Observatory</h1>
<p class="small">Egypt-region and Africa case study of the March 2015 and May, August and October 2024 geomagnetic storms, from open IGS/EUREF RINEX data (no login). Version 2.0.0 (case study). Author: Ayat Fakhry. Every figure is reproduced by the code in this repository.</p>
<div class="note"><b>What this is.</b> An open, tested Python pipeline that turns daily GNSS observation files into ionospheric irregularity (ROTI), tracking quality and multi-constellation comparisons, and a first storm case study. <b>What it is not.</b> A peer-reviewed result, a validated ionosphere model, or a precise-positioning (PPP) study. Findings below are "consistent with", from one or two events.</div>

<h2>1. Data and method</h2>
<p>Daily 30 s RINEX 3 observation files and broadcast navigation files come from the BKG mirror of the IGS and EUREF (EPN) networks (open HTTPS, no account). 13 stations from Spain to South Africa were used for May 2024; no Egyptian station is openly available there, so the Egypt-region stations are Crete (TUC2), Cyprus (ASGA, NICO), Israel (BSHM), and Turkey (ISTA).</p>
<p>For each satellite the geometry-free phase (L1 minus L2) gives relative slant TEC. ROTI is the standard deviation over 5 minutes of the rate of TEC (TECU/min), computed only on satellites above 30 degrees elevation (elevation from broadcast ephemeris, own implementation) and after masking cycle slips (jump &gt; 1 m in 30 s). One second-frequency signal per satellite is used for the whole day. Galileo uses E1/E5a and BeiDou B1I/B2 (GEO satellites excluded). Tracking quality: MP1 code multipath and L1 SNR.</p>
<p>Quiet baseline: 7-9 May 2024 (Kp maximum 2.0 to 2.7). Storm day: 10 May (Kp maximum 8.7; 11 May reached Kp 9.0). Kp from GFZ Potsdam (open JSON). The first draft used 6 May as a quiet day; Kp showed it was partly disturbed (Kp 5.3), so it was replaced.</p>

<div class="note"><b>Limitations in brief:</b> four storm events (May, August and October 2024, March 2015), one storm day each; 13 stations in May, 4 in October, 6 in August (GPS only); no Egyptian station data (none is openly available); SPP is GPS-only at three stations; the TEC-map check uses smooth 1-hour global maps and cannot resolve irregularities. Findings are worded as consistent with, not as proof of a mechanism. October does not reproduce the May mid-latitude result, and iono-free SPP shows a null result.</div>
<h2>2. May 2024 storm: GPS ROTI by station</h2>
<img src="storm_vs_quiet.png"><p class="small">Red: 10 May. Grey band: range of the three quiet days. Stations ordered from 41N to 26S.</p>
{T_STORM}
<p>What the data are consistent with:</p>
<ul>
<li>A strong evening (about 20-22 UTC) irregularity enhancement over the western Mediterranean on 10 May: Rabat (34N) peak 1.8 against 0.08, Yebes (Spain) 0.29 against 0.05. Three constellations agree at Rabat (next section).</li>
<li>No meaningful enhancement near Egypt: Crete peak 0.07, Cyprus 0.09, Nicosia and Bet Shemesh flat or small, against baselines of about 0.04 to 0.15.</li>
<li>A weaker post-sunset irregularity peak on 10 May at all five equatorial stations (Djibouti, Addis Ababa, Gabon, Mbarara, Malindi), about 40 to 60 percent lower than the quiet days. This is an observation, not an explanation.</li>
<li>Hartebeesthoek (26S) rises late on 10 May (0.15 against 0.04), still increasing at the end of the day.</li>
</ul>

<h2>3. Three constellations agree</h2>
<img src="multi_constellation.png"><p class="small">GPS, Galileo and BeiDou at Yebes, Rabat and Mbarara, 10 May against 8 May.</p>
{T_PEAKS}
<p class="small">Peak hourly ROTI 17-23 UTC. Day of year 129 = 8 May, 130 = 9 May, 131 = 10 May. 6 May (DOY 127, Kp up to 5.3) is left out of this table. BeiDou at Yebes uses the B2b signal (L7D).</p>

<h2>4. October 2024 storm</h2>
<img src="october_storm.png">{T_OCT}
<p>Baseline: 2, 3 and 5 October (Kp 2 to 3). At Rabat and Yebes the quiet-day evening peaks are as large as on the storm day (the quiet days already show evening peaks at Rabat of 0.7), so this event does <b>not</b> reproduce the May mid-latitude result with this baseline. Hartebeesthoek shows a clear rise on 10 October (0.80 against 0.06). One implication: the May contrast should not be generalised to other storms or seasons. An earlier draft used 7-8 October as quiet days; Kp 6 to 7 showed they were disturbed.</p>

<h2>5. Storm timing against Kp</h2>
<img src="kp_vs_roti.png"><p class="small">Kp (GFZ, 3-hourly) and hourly GPS ROTI, 7 to 10 May 2024 UTC. The Kp rise to 7.7 and 8.7 late on 10 May coincides with the evening ROTI spike at Rabat and Yebes. Mbarara shows its normal post-sunset peaks on the quiet days and a weaker, split peak on 10 May.</p>

<h2>6. Effect on positioning (single-point positioning, broadcast orbits)</h2>
<img src="spp_vs_roti.png">{T_SPP}
<p>Single-point positioning with GPS broadcast ephemeris, 5-minute epochs, elevation above 10 degrees, simple troposphere term, errors against the station's header coordinate (accurate to about a metre). Two solutions: dual-frequency ionosphere-free, and single-frequency with no ionosphere model.</p>
<ul>
<li><b>Dual-frequency ionosphere-free SPP showed no measurable degradation</b> on the storm evening at these three stations (3D RMS 17-23 UTC: Yebes 3.3 m on both days, Rabat 3.2 against 3.1 m, Mbarara 2.6 against 2.7 m), even where ROTI rose from 0.04 to 1.8 (Rabat). Hour-to-hour scatter is larger than any storm-day difference. This is a null result for this method.</li>
<li>The single-frequency Up error with no ionosphere model follows the total electron content, not the irregularities: it was lower on the storm evening at Rabat (10 against 14 m) and Mbarara (3 against 9 m), consistent with lower TEC there that evening. The numbers are bias estimates from one day each, not a correction model.</li>
</ul>

<h2>7. Third event: 12 August 2024 (Kp 8)</h2>
<img src="august_storm.png">{T_AUG}
<p class="small">Peak hourly GPS ROTI, 12 August 2024 against 8 to 10 August (Kp 2.7 or less). Kp was 6.7 to 8 for most of 12 August UTC and 5.7 to 6 in the evening.</p>
<ul>
<li><b>No mid-latitude irregularity enhancement</b> on the evening of 12 August at Yebes, Rabat, Crete or Cyprus (all at or below their quiet-day levels). This event, like October, does not reproduce the May result.</li>
<li><b>The post-sunset equatorial peak at Mbarara is almost absent</b> (peak 0.04 against 1.4 on the quiet days; receiver tracking complete on all four days, 26 slips against 100 to 130). This is consistent with the weaker post-sunset peaks seen in May, here much stronger. We state the observation only.</li>
</ul>

<h3>Fourth event: 17 March 2015 (St Patrick's Day storm, Kp 7.7)</h3>
<img src="march2015_storm.png">{T_MAR}
<p class="small">GPS ROTI, 17 March 2015 against 13 to 15 March (Kp 3.3 or less). Older RINEX files were read with a separate RINEX 2 path (legacy module). Kp was 7.3 to 7.7 from 12 to 24 UTC.</p>
<ul>
<li><b>The post-sunset equatorial/low-latitude peak is absent on the storm day</b> at Libreville (peak 0.07 against 1.2), Malindi (0.06 against 0.7) and Maspalomas (0.08 against 0.7). The same suppression as 12 August 2024 and, more weakly, May 2024. We state the observation only.</li>
<li><b>Small afternoon enhancement over Europe</b> at Villafranca (Spain) and Wettzell (Germany) around 15-18 UTC (peak 0.11 and 0.15 against 0.03 and 0.06). Weak compared with Rabat in May (1.8), consistent with a disturbance only a few times above quiet level.</li>
<li>No change near Cyprus (0.05 against 0.04).</li>
</ul>

<h2>8. Independent check against CODE global ionosphere maps</h2>
<img src="ionex_may.png">{T_ION}
<p class="small">CODE final global ionosphere maps (IONEX, 1 hour, 2.5 by 5 degrees), sampled at each station. Figure: May 2024. Table: mean VTEC 17-23 UTC and peak ROTI, May storm (10 May) against 8-10 May.</p>
<ul>
<li>The maps are smooth and cannot resolve irregularities, so they are a check on background TEC, not on ROTI itself.</li>
<li>In May the maps show higher evening TEC at Rabat (+12 percent) and Yebes (+5 percent), the two stations with the ROTI spike, and 14 to 31 percent lower TEC at the equatorial stations where the post-sunset ROTI peak was weaker. This is consistent with the ROTI results.</li>
<li>It does not hold everywhere: on 12 August Mbarara has about 45 percent higher map TEC while its ROTI peak almost vanished, and the mid-latitude stations show 26 to 42 percent lower TEC with no ROTI change. TEC level alone does not predict ROTI.</li>
</ul>

<h2>9. Tracking quality by station</h2>
{T_QUAL}
<p class="small">Mean of the days processed. Not validated against an independent reference.</p>

<h2>10. What was tested, and what failed</h2>
<p>Seven checks were fixed before this rebuild, each with a threshold taken from the size of effect a positioning user would notice. Two are null tests: they pass when the effect expected to be absent is absent. Two effects were confirmed, two nulls held, and three checks failed. The failures are part of the result and are not removed.</p>
{T_CRIT}
<p class="small">Criteria were written on data already analysed once in v1.x, so this is not a blind pre-registration; that caveat and the full numbers are in <code>results/criteria.md</code>. One criterion was revised: a bare ratio test for the Egypt region failed at Bet Shemesh (0.20 against 0.06 TECU/min, 3.1x) where a 0.06 baseline makes a ratio meaningless, so the criterion compares magnitude with the Rabat peak instead.</p>

<h2>11. The ionosphere between two receivers</h2>
<p>Relative positioning assumes two receivers see the same sky. A horizontal gradient in electron content breaks that assumption, and one TECU is 0.1624 m of range at L1, so a gradient of 6 mm/km leaves about 18 cm unmodelled across a 30 km baseline. The gradient of the CODE maps is computed at every station and converted to mm/km.</p>
{T_GRAD}
<ul>
<li><b>The background gradient is 1 to 10 mm/km</b> at these latitudes, which is enough to matter for a baseline of tens of kilometres that has no ionosphere model. The largest hourly value in the set is 15.2 mm/km at Rabat on 10 October 2024, about 46 cm over 30 km.</li>
<li><b>It does not rise systematically on storm evenings.</b> The median is unchanged at 1.8 mm/km (95% interval {UNC["gradient"]["median_quiet_mm_per_km"]["lo"]:.1f} to {UNC["gradient"]["median_quiet_mm_per_km"]["hi"]:.1f}, bootstrap over stations), and only 31 percent of stations in May, 15 percent in August and 8 percent in October reach 1.5 times their quiet level (check C7).</li>
<li><b>A second analysis centre gives the same picture.</b> Repeating the gradient from ESA/ESOC final maps instead of CODE changes the median by a factor of {VAL["gradient_median_ratio_esa_over_code"]:.2f}, and vertical TEC differs by {VAL["vtec_rms_median"]:.1f} TECU RMS at these stations. That is agreement between two independent analyses, not agreement with truth; it was added after the declared checks and is reported as post-hoc.</li>
<li><b>At Rabat the gradient was lower on 10 May than on the quiet days</b> (3.1 against 3.9 mm/km) while ROTI rose twelvefold. The irregularity signature is small-scale and sits below the resolution of a 2.5 by 5 degree map, so a gradient product built from these maps would not have flagged that evening. This is a limit of map-based monitoring, not evidence of a quiet ionosphere.</li>
</ul>

<h2>12. Limitations (read before citing)</h2>
<ul>
<li>One storm in two seasons, one to three quiet days per baseline, 13 stations in May and 4 in October.</li>
<li>ROTI is a proxy for irregularities, not a scintillation measurement; the CODE global maps used for the TEC check are smooth (1 hour, 2.5 by 5 degrees) and cannot resolve irregularities</li>
<li>RINEX 4 files cannot be read by the library used (one Spanish station skipped). BeiDou excludes GEO satellites; the BeiDou time-scale offset of 14 s is ignored in the elevation step.</li>
<li>Positioning check is SPP only (broadcast orbits, simple troposphere, three stations, two days); no PPP, and no dual-frequency effect was detected.</li>
<li>No Egyptian station data are included; the NRIAG network lists 14 stations but no open download was found.</li>
</ul>

<h2>13. Reproduce</h2>
<pre>pip install georinex hatanaka pandas matplotlib pytest
PYTHONPATH=src python -m pytest -q
PYTHONPATH=src python -m gnssobs.pipeline --stations RABT00MAR --doys 131 --out data
PYTHONPATH=src python -m gnssobs.multi --stations RABT00MAR --doys 131 --out data
PYTHONPATH=src python -m gnssobs.report
python -m gnssobs.gradient
PYTHONPATH=src python scripts/build_results.py</pre>
<p class="small">Data: IGS and EUREF via igs.bkg.bund.de; Kp: GFZ Potsdam. Please cite the IGS/EUREF networks and GFZ when reusing results.</p>
"""
head = f"<!doctype html><html><head><meta charset='utf-8'><title>GNSS Ionosphere Observatory</title><style>{CSS}</style></head><body>"
open("docs/report.html", "w").write(head + BODY + "</body></html>")
print("built")
