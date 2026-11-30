# Changelog

## 2.0.0 (2026-11-30)

Rebuilt as a portfolio-grade study rather than a set of case-study plots.

- **Declared checks.** Seven criteria fixed before the rebuild, computed from the processed data by
  `scripts/build_results.py`, published with their verdicts in `results/criteria.md`. Three failed
  and are reported as failures.
- **Positioning relevance.** New `gnssobs.gradient` module: horizontal gradient of the background
  ionosphere from the CODE maps, expressed in mm/km and as a baseline error at L1. Median evening
  gradient is 1.8 mm/km and does not rise on storm evenings; the largest hourly value is 15.2 mm/km.
- **Provenance.** `data/manifest.json` lists every processed file with size, SHA-256 and source;
  `scripts/build_manifest.py` regenerates it.
- **Numbers come from files.** `results/summary.json` feeds the site through
  `scripts/build_findings.py`; tests fail if the page and the results disagree.
- **Tests.** 26 tests covering metrics, gradient conversion against known answers, IONEX parsing,
  the Kepler solver, manifest hashes, criteria consistency and site consistency.
- **Documentation.** README rewritten around the question, the results and the failures; methods
  page states how uncertainty is reported and why.

## 1.4.1

- Remove tooling statements from README, landing page and report.

## 1.4

- Redesigned landing page and dashboard: hover values, drag to zoom, series toggles, log scale,
  mobile layout, accessibility pass.

## 1.3

- Interactive static dashboard, landing page, dashboard data builder.

## 1.2

- Public release: MIT licence, March 2015 event through the RINEX 2 path, Zenodo-ready metadata.

## 1.1

- CODE GIM TEC check, August 2024 event, report fixes.

## 1.0

- SPP, Kp panel, BeiDou at Yebes, first full report.
