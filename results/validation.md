# Cross-centre check against ESA maps

Post-hoc addition, written after the seven declared checks were evaluated. Compares vertical TEC and the horizontal gradient at the 13 station points from CODE final maps (the input to the Observatory) against ESA/ESOC final maps, a different analysis centre. It measures cross-centre agreement, not either product against truth.

Source: ESA final global ionosphere maps, navigation-office.esa.int, 2-hourly, no account required. Window 17-23 UTC, 52 station-days.

| quantity | value |
| --- | --- |
| median VTEC bias, ESA minus CODE (TECU) | 1.22 |
| VTEC bias range across station-days (TECU) | -12.5 to 4.62 |
| median RMS difference in VTEC (TECU) | 2.38 |
| largest RMS difference in VTEC (TECU) | 14.45 |
| median ratio of gradients, ESA over CODE | 0.87 |

One TECU is about 16 cm of L1 range delay, so a bias of a few TECU is tens of centimetres of
absolute range - larger than the gradient signal itself, which is why the gradient is compared
as a ratio and the absolute VTEC is reported separately.
