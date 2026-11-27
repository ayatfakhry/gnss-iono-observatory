# GNSS Ionosphere & Positioning Quality Observatory

Open Python pipeline that turns daily IGS/EUREF GNSS observation files into ionospheric irregularity (ROTI) and tracking-quality metrics, with a four-event geomagnetic-storm case study (March 2015, May, August and October 2024) for Africa, the Mediterranean and Egypt-region stations. All data are downloaded from the open BKG mirror (no account, no cost). Status: v1.2 case study, public release under the MIT license.

Figures are reproduced by the code. Findings are case-study observations ("consistent with"), not validated results. See `report.pdf`, `docs/index.html` (overview), `docs/dashboard.html` (interactive, static: hover values, drag to zoom, toggle series, log scale, data tables) and `docs/report.html`. The dashboard reads `docs/data/dashboard.json`, built by `python scripts/build_dashboard_data.py`.

Current version: v1.4.1.

## Website (`docs/`, GitHub Pages)
- `docs/index.html`, `dashboard.html`, `learn.html`, `methods.html`: the main site (plain-language guide, interactive dashboard, methods and limits).
- `docs/classic/`: the earlier overview and dashboard, still working.
- `docs/report.html` and `report.pdf`: the full report. `docs/status.html`: live status page example.

## What it does
- `gnssobs.fetch`: downloads RINEX 3 obs + broadcast nav (IGS, falls back to EUREF/EPN)
- `gnssobs.ephemeris`: broadcast ephemeris, satellite position, elevation (GPS, Galileo, BeiDou)
- `gnssobs.metrics`: geometry-free phase, cycle-slip mask, relative STEC, ROTI, MP1 multipath, completeness
- `gnssobs.pipeline`: GPS ROTI + quality per station-day (CSV, cached)
- `gnssobs.multi`: GPS / Galileo / BeiDou ROTI (one signal per satellite per day)
- `gnssobs.spp`: single-point positioning (iono-free and single-frequency) against the header coordinate
- `gnssobs.ionex`: CODE global ionosphere map reader (open BKG mirror, IGSac/products) for an independent TEC check
- `gnssobs.legacy`: RINEX 2 path for older events (2015 St Patrick's storm)
- `gnssobs.drilldown`: per-satellite check for artifact hunting
- `gnssobs.report`: storm vs quiet figures and tables
- `gnssobs.status`: latest-day status page generator (scheduled workflow template, not enabled)

## Run
```
pip install -r requirements.txt
PYTHONPATH=src python -m pytest -q
PYTHONPATH=src python -m gnssobs.pipeline --stations RABT00MAR --doys 131 --out data
PYTHONPATH=src python -m gnssobs.report
python scripts/build_site.py   # docs/index.html and docs/report.html
```
About 20 s per station-day for GPS, 60 s for three constellations on one CPU.

## Limitations
One storm per season, 1 to 3 quiet days per baseline, no independent TEC-map comparison, positioning check is SPP only (no PPP, null result for dual-frequency), RINEX 4 files unsupported by georinex, BeiDou GEO excluded, no Egyptian station data (NRIAG lists 14 stations but no open download was found).

## Data and credits
IGS and EUREF (EPN) station data via igs.bkg.bund.de; Kp index from GFZ Potsdam (kp.gfz.de). Please cite them when reusing results.

Note: BeiDou at Yebes needed the L7D code (B2b); fixed in v1.0. Only 10 May was recomputed for Yebes BeiDou.

## Null and non-reproduced results
- October 2024 does not reproduce the May mid-latitude ROTI spike at Rabat/Yebes (quiet-day evening peaks are already large).
- Dual-frequency iono-free SPP shows no measurable degradation on the storm evening.
- No enhancement near Egypt (Crete, Cyprus, Israel) in May.
- Equatorial post-sunset reduction is an observation without a claimed mechanism.
- 12 Aug 2024 (Kp 8): no mid-latitude enhancement; Mbarara post-sunset peak almost absent. TEC maps do not predict ROTI by level alone (Mbarara map TEC was higher that evening).
- The TEC-map check cannot resolve irregularities (1 h, 2.5x5 degree maps).
- 17 Mar 2015 (Kp 7.7): post-sunset peak absent at three low-latitude stations; only a weak afternoon enhancement over Spain and Germany. Sep 2017 not included (different archive layout on the open mirror).
- Release: see RELEASE.md (Zenodo-ready files included; no Zenodo DOI minted yet).
