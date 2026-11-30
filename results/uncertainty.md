# Uncertainty on the headline numbers

Post-hoc addition, written after the seven declared checks were evaluated. Percentile bootstrap, 5000 resamples, seed 20261130. Unit: stations for the gradient medians and their ratio (13 stations); hours inside 17-23 UTC for the Rabat ROTI peaks.

| number | value | 95% interval |
| --- | --- | --- |
| median evening gradient, quiet days (mm/km) | 1.78 | 1.22 to 2.1 |
| median evening gradient, storm evenings (mm/km) | 1.79 | 1.41 to 2.25 |
| storm over quiet gradient | 1.01 | 0.72 to 1.76 |
| Rabat ROTI storm peak (TECU/min) | 1.822 | 0.883 to 1.822 |
| Rabat ROTI quiet peak (TECU/min) | 0.146 | 0.037 to 0.146 |
| Rabat ROTI storm over quiet (check C1) | 12.4 | 6.0 to 47.5 |

The gradient intervals are wide because there are only thirteen stations and they are resampled
as the unit. The Rabat intervals come from the hours inside the evening window on one storm day
and three quiet days, so they describe that evening, not how the station behaves in another storm.

For a peak the bootstrap interval is one-sided by construction: a resampled maximum can never
exceed the largest value actually observed, so only the lower end carries information.
