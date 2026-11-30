# GNSS Ionosphere & Positioning Quality Observatory

[![tests](https://github.com/ayatfakhry/gnss-iono-observatory/actions/workflows/ci.yml/badge.svg)](https://github.com/ayatfakhry/gnss-iono-observatory/actions/workflows/ci.yml)
[![python](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![licence](https://img.shields.io/badge/licence-MIT-green)](LICENSE)

What four geomagnetic storms did to GNSS signals over Africa and the Mediterranean, measured from
raw carrier phase, checked against independent ionosphere maps, and tested against the position
solution. Free public data, no accounts, MIT licence.

**Site** https://ayatfakhry.github.io/gnss-iono-observatory/ ·
**Dashboard** https://ayatfakhry.github.io/gnss-iono-observatory/dashboard.html ·
**Report** [report.pdf](report.pdf) ·
**Declared checks** [results/criteria.md](results/criteria.md) ·
**Uncertainty** [results/uncertainty.md](results/uncertainty.md) · **Cross-centre check** [results/validation.md](results/validation.md) ·
**Quickstart** [notebooks/quickstart.ipynb](notebooks/quickstart.ipynb)

## The question

Space weather is usually reported as an index: Kp, Dst, TEC. A positioning engineer needs a
different answer. Does the ionosphere actually degrade a solution, where, when, and by how much?
This project answers that for four storms with three independent measurements per event:
irregularity from raw carrier phase (ROTI), background electron content from global maps, and the
error of a real position solution computed from the same files.

## Headline results

| Result | Value |
|---|---|
| Rabat, evening of 10 May 2024 | 1.82 TECU/min against 0.15 at worst on three quiet days, **12x** |
| Same evening, three constellations | GPS 13x, Galileo 49x, BeiDou 31x at Rabat |
| Egypt region, same evening | every station below 11% of the Rabat peak |
| Repeat in other storms | **1 of 3**; August and October 2024 do not reproduce it |
| Dual-frequency positioning | within 6% at all three stations, a **null result** |
| TEC level as a predictor | Spearman +0.27 across 3 storms and 18 station-days, **fails** |
| Background gradient, storm evenings | median 1.8 mm/km, unchanged; largest 15.2 mm/km at Rabat, about 46 cm over a 30 km baseline |

The interesting part is the shape of the answer, not one number: a storm of Kp 8.7 produced a
strong mid-latitude irregularity event over Morocco, three storms of similar strength did not
repeat it, and the position solution with two frequencies did not notice any of them. Read the
null results before quoting the positive one.

## What was tested, and what failed

Seven checks were fixed before the rebuild, each with a threshold tied to something a positioning
user would notice. Two are null tests. **Two effects were confirmed, two expected nulls held, and
three checks failed.** Failures stay in the table.

| ID | Check | Result | Verdict |
|----|-------|--------|---------|
| C1 | May enhancement at Rabat, >= 5x quiet | 12x | pass |
| C2 | Present in GPS, Galileo and BeiDou, each >= 3x | 13x, 49x, 31x | pass |
| C3 | Egypt region below 20% of the Rabat peak | max 11% | null held |
| C4 | Enhancement repeats in >= 2 of 3 storms | 1 of 3 | **fail** |
| C5 | Dual-frequency 3D RMS within 20% | max 6% | null held |
| C6 | TEC level predicts irregularity, rho >= 0.5 | +0.27 | **fail** |
| C7 | Background gradient up >= 1.5x at half the stations | 31%, 15%, 8% | **fail** |

The criteria were written at the start of this rebuild on data already analysed once, so they are
not a blind pre-registration. That caveat, the full numbers and the one criterion that was revised
are in [results/criteria.md](results/criteria.md).

## How it works

```
RINEX 3 obs + nav  ->  geometry-free phase  ->  cycle-slip mask  ->  ROTI, MP1, SNR
       |                      |                                          |
       |                      +-> elevation from broadcast ephemeris -----+
       |                                                                 |
       +-> single-point positioning (iono-free and single-frequency) -----+
                                                                         v
CODE IONEX maps -> VTEC and horizontal gradient at each station -> results/criteria.json
```

| Module | Role |
|---|---|
| `gnssobs.fetch` | daily RINEX and broadcast navigation from the open BKG mirror, IGS with EUREF fallback |
| `gnssobs.ephemeris` | broadcast ephemeris parsing, Kepler solver, satellite position, elevation |
| `gnssobs.metrics` | geometry-free phase, slip mask, relative STEC, ROTI, MP1 multipath, completeness |
| `gnssobs.pipeline` | per station-day ROTI and tracking quality, cached to CSV |
| `gnssobs.multi` | GPS, Galileo and BeiDou ROTI, one signal per satellite per day |
| `gnssobs.spp` | single-point positioning against the station's header coordinate |
| `gnssobs.ionex` | CODE global ionosphere map reader and bilinear sampling |
| `gnssobs.gradient` | horizontal gradient of the maps, converted to mm/km and baseline error |
| `gnssobs.report` | storm against quiet figures and summary tables |
| `scripts/build_results.py` | the declared checks and headline numbers, from the processed data |
| `scripts/build_findings.py` | fills the numbers on the site from `results/` |

## Data

| Source | What | Access |
|---|---|---|
| IGS and EUREF (EPN) via the BKG mirror | daily 30 s RINEX 3 observations, broadcast navigation | open HTTPS, no account |
| GFZ Potsdam | Kp index | open JSON |
| CODE | final global ionosphere maps (IONEX), 1 h, 2.5 by 5 degrees | same mirror |

Raw files are not bundled; the scripts download them. Every processed file in `data/` is listed in
[`data/manifest.json`](data/manifest.json) with its size, SHA-256 and source, and a test fails if
the manifest and the files disagree.

## Reproduce

```
pip install -e .                       # or: pip install -r requirements.txt
# tested on Python 3.10 and 3.11
python -m pytest -q                       # 26 tests
python -m gnssobs.pipeline --stations RABT00MAR --doys 131 --out data
python -m gnssobs.multi --stations RABT00MAR --doys 131 --out data
python -m gnssobs.report                  # figures and summary tables
python -m gnssobs.gradient                # gradient summary
python scripts/build_results.py           # criteria and headline numbers
python scripts/build_dashboard_data.py && python scripts/build_findings.py
```

About 20 s per station-day for GPS and 60 s for three constellations on one CPU. The whole case
study is roughly 90 station-days.

## Limitations

- **Four events, one storm day each**, with one to three quiet days as the baseline. This is a case
  study. Uncertainty is given as the range across quiet days, not as a standard error: three
  baseline days cannot support a confidence interval, and quoting one would be false precision.
- **ROTI is a proxy** for irregularities, not a scintillation measurement. Hourly means hide short
  bursts, and the 30 s sampling sets the shortest scale the index can see.
- **No Egyptian station data.** None is openly downloadable. The nearest stations are Crete, Cyprus,
  Israel and Turkey, which is why the Egypt-region result is a statement about the region, not the
  country.
- **The maps are smooth.** At 1 hour and 2.5 by 5 degrees a global map cannot resolve the structure
  that produces scintillation, so the gradient numbers are a lower bound and the TEC check is about
  the background field only.
- **Positioning is SPP**, GPS only, broadcast orbits, three stations, two days, header coordinates
  accurate to about a metre. No PPP and no network solution were tested.
- **Not used:** RINEX 4 files and BeiDou GEO satellites. The 2015 event uses a separate RINEX 2 path.
- **Not peer reviewed.** Every figure is produced by the code and the data are open, so the numbers
  can be checked, but no independent review has happened.

## Null and non-reproduced results

- October 2024 does not reproduce the May mid-latitude spike at Rabat and Yebes; the quiet-day
  evening peaks there are already large.
- August 2024 (Kp 8) shows no mid-latitude enhancement, and Mbarara's post-sunset peak almost
  disappears (0.04 against 1.4 TECU/min on quiet days).
- Dual-frequency ionosphere-free positioning shows no measurable degradation on the storm evening.
- No enhancement near Egypt on the scale of the Rabat one.
- TEC level does not predict irregularity: Mbarara had higher map TEC on the evening its ROTI was
  lowest.
- Background gradient does not rise systematically on storm evenings.
- March 2015 (Kp 7.7) shows only a weak afternoon enhancement over Spain and Germany, and the usual
  post-sunset peak is absent at Libreville, Malindi and Maspalomas.

## Repository layout

```
src/gnssobs/     pipeline modules
scripts/         site, dashboard, results and manifest builders
data/            processed CSV, ionosphere maps, Kp, manifest.json
figures/         figures and summary tables, all produced by the code
results/         criteria.json, summary.json, criteria.md
tests/           metrics, gradient, IONEX, provenance, results and site consistency
docs/            the published site (GitHub Pages)
report.pdf       the full report
```

## Author, licence, citation

Ayat Fakhry. MIT licence. Citation details in `CITATION.cff`; please also credit IGS, EUREF, GFZ
Potsdam and CODE. No DOI has been minted yet; `RELEASE.md` lists what is needed for a Zenodo
release.
