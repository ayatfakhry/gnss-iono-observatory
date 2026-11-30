# Declared criteria and outcomes

Fixed at the start of the v2.0 rebuild, on data that had already been analysed in v1.x, so this is not a blind pre-registration. Thresholds were chosen from the size of the effect a positioning user would notice, not from the values obtained. Failures are kept in the table.

| ID | Question | Metric | Threshold | Value | Verdict |
|----|----------|--------|-----------|-------|---------|
| C1 | Does the May 2024 storm raise evening ROTI at the mid-latitude station Rabat? | Rabat peak hourly ROTI, 17-23 UTC, 10 May divided by the largest quiet-day peak | >= 5x | 12x | pass |
| C2 | Is the May enhancement at Rabat present in all three constellations? | storm/quiet peak ratio at Rabat for GPS, Galileo and BeiDou | every system >= 3x | GPS 13x, Galileo 49x, BeiDou 31x | pass |
| C3 | Did the Egypt region see an enhancement on the scale of the Rabat one? | largest storm-evening peak among Crete, Cyprus, Nicosia, Bet Shemesh and Istanbul, as a share of the Rabat peak | < 20% of Rabat at every station | max 11% of Rabat (null confirmed) | pass |
| C4 | Does the mid-latitude evening enhancement repeat in other storms? | number of storms (May, Aug, Oct 2024) with any 30-45 degree station reaching 5x quiet | >= 2 of 3 events | 1 of 3 | **fail** |
| C5 | Does dual-frequency (ionosphere-free) positioning degrade on the storm evening? | largest relative change in 3D RMS, 17-23 UTC, storm day against quiet day | within 20% at every station | max 6% (null confirmed) | pass |
| C6 | Does the background TEC level from the maps predict the irregularity change? | Spearman rank correlation between VTEC change and peak-ROTI change, all stations and three storms | rho >= 0.5 | rho +0.27 | **fail** |
| C7 | Does the background ionospheric gradient rise on storm evenings? | share of stations whose 17-23 UTC median gradient is >= 1.5x quiet, per storm | >= 50% of stations in >= 2 of 3 storms | may 31%, aug 15%, oct 8% | **fail** |

Totals: 2 supported, 2 null results confirmed, 3 failed, of 7.
