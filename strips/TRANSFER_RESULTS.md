# Scroll 3 transfer measurements

The same geometry screen and candidate placements apply to both estimators. A Scroll 3 component is a local piece of the cropped mesh. Its ID does not establish winding identity. See [methods and interpretation](TRANSFER.md).

## All eight cubes, including exclusions

The offset is the location in voxels of the strongest mean CT response along mesh normals, scanned from −24 to +24. Peak − center reports the change in mean 8-bit intensity. No coordinates were shifted.

| Cube | Components | Centers | Peak offset | Peak − center | Missing or folded | Margin | Steep | Sparse competitors | Eligible |
|---|---|---|---|---|---|---|---|---|---|
| s3_00994_00494_01994_512 | 25 | 2367 | -16 | 0.678 | 180 | 0 | 2 | 8 | 10 |
| s3_00994_01994_00494_512 | 28 | 3761 | +3 | 1.200 | 218 | 2 | 4 | 0 | 0 |
| s3_00994_02494_01494_512 | 27 | 3202 | +3 | 1.167 | 140 | 4 | 6 | 22 | 44 |
| s3_01994_01494_00994_512 | 27 | 8861 | +4 | 1.755 | 204 | 0 | 6 | 0 | 6 |
| s3_01994_01994_01494_512 | 28 | 9260 | +4 | 3.145 | 186 | 4 | 14 | 4 | 16 |
| s3_02994_02494_01994_512 | 29 | 3670 | +5 | 4.578 | 162 | 4 | 8 | 0 | 58 |
| s3_03494_01494_00494_512 | 32 | 3407 | +13 | 1.341 | 256 | 0 | 0 | 0 | 0 |
| s3_04494_00994_01494_512 | 31 | 5009 | +5 | 2.832 | 176 | 2 | 0 | 3 | 67 |

| Cube | Tasks | Zero paths | Path uses | Distinct seeds | Cue sites | Assessable |
|---|---|---|---|---|---|---|
| s3_00994_00494_01994_512 | 10 | 2 | 17 | 17 | 22609 | 387830 |
| s3_00994_01994_00494_512 | 0 | 0 | 0 | 0 | 0 | 0 |
| s3_00994_02494_01494_512 | 44 | 11 | 70 | 66 | 98046 | 1524139 |
| s3_01994_01494_00994_512 | 6 | 6 | 0 | 0 | 0 | 213714 |
| s3_01994_01994_01494_512 | 16 | 3 | 28 | 25 | 45201 | 640822 |
| s3_02994_02494_01994_512 | 58 | 8 | 138 | 132 | 232706 | 2454432 |
| s3_03494_01494_00494_512 | 0 | 0 | 0 | 0 | 0 | 0 |
| s3_04494_00994_01494_512 | 67 | 23 | 95 | 89 | 152620 | 2475407 |
| All | 201 | 53 | 348 | 329 | 551182 | 7696344 |

## Surface errors

Hits are pooled over assessable positions. Sustained means a track with eight consecutive hits. Absolute Y errors and agreement within six voxels include all test positions. The far edge is reported separately. The sensitivity group excludes both flagged cubes.

| Estimator | Group | Method | Hits | Hit rate | Sustained | MAE | Near | End MAE |
|---|---|---|---|---|---|---|---|---|
| original | All | CT only | 1123416 | 14.597% | 46.21% | 12.554 | 40.88% | 21.540 |
| original | All | Initial tangent | 1135832 | 14.758% | 46.86% | 12.667 | 41.20% | 22.151 |
| original | All | Ridge offsets | 1111422 | 14.441% | 46.15% | 12.529 | 41.19% | 21.482 |
| original | All | Reflected offsets | 1200392 | 15.597% | 48.71% | 13.074 | 40.22% | 22.680 |
| original | Without flagged | CT only | 1033375 | 14.139% | 45.59% | 12.381 | 41.42% | 21.021 |
| original | Without flagged | Initial tangent | 1035699 | 14.171% | 46.06% | 12.488 | 41.82% | 21.646 |
| original | Without flagged | Ridge offsets | 1025362 | 14.030% | 45.64% | 12.364 | 41.70% | 20.967 |
| original | Without flagged | Reflected offsets | 1094237 | 14.972% | 47.96% | 12.884 | 40.82% | 22.175 |
| original | +Z | CT only | 639691 | 16.512% | 53.80% | 14.402 | 36.93% | 23.246 |
| original | +Z | Initial tangent | 661663 | 17.080% | 55.18% | 14.620 | 36.99% | 24.114 |
| original | +Z | Ridge offsets | 642816 | 16.593% | 54.10% | 14.434 | 37.21% | 23.451 |
| original | +Z | Reflected offsets | 683145 | 17.634% | 56.07% | 14.924 | 36.37% | 24.423 |
| original | +X | CT only | 483725 | 12.655% | 38.54% | 10.687 | 44.87% | 19.817 |
| original | +X | Initial tangent | 474169 | 12.405% | 38.45% | 10.695 | 45.46% | 20.168 |
| original | +X | Ridge offsets | 468606 | 12.260% | 38.11% | 10.605 | 45.20% | 19.493 |
| original | +X | Reflected offsets | 517247 | 13.532% | 41.28% | 11.207 | 44.11% | 20.920 |
| wide | All | CT only | 1211582 | 15.742% | 45.13% | 14.404 | 42.90% | 22.227 |
| wide | All | Initial tangent | 1206878 | 15.681% | 45.06% | 14.241 | 43.16% | 22.102 |
| wide | All | Ridge offsets | 1215605 | 15.795% | 45.30% | 14.450 | 42.46% | 22.217 |
| wide | All | Reflected offsets | 1268797 | 16.486% | 46.97% | 14.610 | 41.88% | 22.589 |
| wide | Without flagged | CT only | 1150080 | 15.736% | 45.00% | 14.358 | 43.41% | 22.360 |
| wide | Without flagged | Initial tangent | 1143104 | 15.641% | 44.79% | 14.210 | 43.56% | 22.199 |
| wide | Without flagged | Ridge offsets | 1154011 | 15.790% | 45.19% | 14.410 | 42.97% | 22.353 |
| wide | Without flagged | Reflected offsets | 1203243 | 16.464% | 46.67% | 14.580 | 42.26% | 22.675 |
| wide | +Z | CT only | 880806 | 22.736% | 64.85% | 19.526 | 32.92% | 30.109 |
| wide | +Z | Initial tangent | 839035 | 21.658% | 62.26% | 19.066 | 34.20% | 29.332 |
| wide | +Z | Ridge offsets | 875212 | 22.592% | 64.42% | 19.511 | 32.74% | 29.984 |
| wide | +Z | Reflected offsets | 853291 | 22.026% | 63.29% | 19.280 | 33.59% | 29.593 |
| wide | +X | CT only | 330776 | 8.654% | 25.21% | 9.231 | 52.97% | 14.268 |
| wide | +X | Initial tangent | 367843 | 9.623% | 27.70% | 9.369 | 52.21% | 14.800 |
| wide | +X | Ridge offsets | 340393 | 8.905% | 25.98% | 9.339 | 52.27% | 14.373 |
| wide | +X | Reflected offsets | 415506 | 10.870% | 30.48% | 9.894 | 50.25% | 15.515 |

## Paired guidance effect

Ridge offsets minus the named control, in percentage points. A negative value favors Ridge. Better, tied and worse count directional tasks.

| Estimator | Group | Control | Pooled Δ | Median Δ | Better | Tied | Worse | Range |
|---|---|---|---|---|---|---|---|---|
| original | All | CT only | -0.156 | +0.000 | 67 | 77 | 57 | -11.96 to +10.45 |
| original | All | Initial tangent | -0.317 | +0.000 | 65 | 70 | 66 | -21.57 to +12.85 |
| original | All | Reflected offsets | -1.156 | +0.000 | 75 | 67 | 59 | -23.48 to +12.18 |
| original | Without flagged | CT only | -0.110 | +0.000 | 62 | 72 | 57 | -11.96 to +10.45 |
| original | Without flagged | Initial tangent | -0.141 | +0.000 | 62 | 66 | 63 | -21.57 to +12.85 |
| original | Without flagged | Reflected offsets | -0.942 | +0.000 | 72 | 63 | 56 | -20.41 to +12.18 |
| original | +Z | CT only | +0.081 | +0.000 | 29 | 43 | 29 | -6.24 to +5.58 |
| original | +Z | Initial tangent | -0.487 | +0.000 | 31 | 41 | 29 | -21.57 to +12.08 |
| original | +Z | Reflected offsets | -1.041 | +0.000 | 34 | 40 | 27 | -23.48 to +12.18 |
| original | +X | CT only | -0.396 | +0.000 | 38 | 34 | 28 | -11.96 to +10.45 |
| original | +X | Initial tangent | -0.146 | +0.000 | 34 | 29 | 37 | -13.77 to +12.85 |
| original | +X | Reflected offsets | -1.273 | +0.000 | 41 | 27 | 32 | -17.56 to +8.44 |
| wide | All | CT only | +0.052 | +0.000 | 43 | 91 | 67 | -8.78 to +11.76 |
| wide | All | Initial tangent | +0.113 | +0.000 | 59 | 81 | 61 | -14.35 to +13.25 |
| wide | All | Reflected offsets | -0.691 | +0.000 | 79 | 72 | 50 | -13.86 to +14.19 |
| wide | Without flagged | CT only | +0.054 | +0.000 | 40 | 86 | 65 | -8.78 to +11.76 |
| wide | Without flagged | Initial tangent | +0.149 | +0.000 | 54 | 78 | 59 | -14.35 to +13.25 |
| wide | Without flagged | Reflected offsets | -0.674 | +0.000 | 74 | 69 | 48 | -13.86 to +14.19 |
| wide | +Z | CT only | -0.144 | +0.000 | 25 | 42 | 34 | -8.78 to +6.57 |
| wide | +Z | Initial tangent | +0.934 | +0.000 | 21 | 41 | 39 | -14.35 to +12.25 |
| wide | +Z | Reflected offsets | +0.566 | +0.000 | 27 | 39 | 35 | -12.61 to +11.44 |
| wide | +X | CT only | +0.252 | +0.000 | 18 | 49 | 33 | -3.70 to +11.76 |
| wide | +X | Initial tangent | -0.718 | +0.000 | 38 | 40 | 22 | -10.83 to +13.25 |
| wide | +X | Reflected offsets | -1.965 | -0.541 | 52 | 33 | 15 | -13.86 to +14.19 |

## Paired estimator effect

Wide minus original in percentage points, with the guidance method fixed. A negative value favors the wide estimator.

| Group | Method | Pooled Δ | Median Δ | Better | Tied | Worse |
|---|---|---|---|---|---|---|
| All | CT only | +1.146 | +0.000 | 99 | 9 | 93 |
| All | Initial tangent | +0.923 | +0.000 | 99 | 6 | 96 |
| All | Ridge offsets | +1.354 | +0.000 | 100 | 10 | 91 |
| All | Reflected offsets | +0.889 | +0.005 | 96 | 4 | 101 |
| Without flagged | CT only | +1.597 | +0.000 | 93 | 8 | 90 |
| Without flagged | Initial tangent | +1.470 | +0.000 | 93 | 6 | 92 |
| Without flagged | Ridge offsets | +1.760 | +0.000 | 94 | 9 | 88 |
| Without flagged | Reflected offsets | +1.491 | +0.065 | 90 | 4 | 97 |
| +Z | CT only | +6.224 | +4.732 | 34 | 1 | 66 |
| +Z | Initial tangent | +4.579 | +3.814 | 35 | 1 | 65 |
| +Z | Ridge offsets | +5.999 | +4.219 | 35 | 1 | 65 |
| +Z | Reflected offsets | +4.392 | +3.064 | 33 | 1 | 67 |
| +X | CT only | -4.001 | -1.880 | 65 | 8 | 27 |
| +X | Initial tangent | -2.782 | -1.022 | 64 | 5 | 31 |
| +X | Ridge offsets | -3.354 | -1.688 | 65 | 9 | 26 |
| +X | Reflected offsets | -2.662 | -1.077 | 63 | 3 | 34 |

## Competitor-hit rates by cube

| Cube | Estimator | CT only | Initial tangent | Ridge offsets | Reflected offsets |
|---|---|---|---|---|---|
| s3_00994_00494_01994_512 | original | 23.217% | 25.819% | 22.190% | 27.372% |
| s3_00994_00494_01994_512 | wide | 15.858% | 16.444% | 15.882% | 16.903% |
| s3_00994_01994_00494_512 | original | — | — | — | — |
| s3_00994_01994_00494_512 | wide | — | — | — | — |
| s3_00994_02494_01494_512 | original | 15.510% | 16.031% | 15.956% | 16.893% |
| s3_00994_02494_01494_512 | wide | 20.921% | 20.218% | 20.590% | 21.116% |
| s3_01994_01494_00994_512 | original | 12.712% | 12.712% | 12.712% | 12.712% |
| s3_01994_01494_00994_512 | wide | 16.669% | 16.669% | 16.669% | 16.669% |
| s3_01994_01994_01494_512 | original | 15.035% | 14.235% | 15.353% | 15.056% |
| s3_01994_01994_01494_512 | wide | 13.683% | 13.449% | 13.806% | 14.210% |
| s3_02994_02494_01994_512 | original | 9.935% | 9.790% | 9.642% | 10.758% |
| s3_02994_02494_01994_512 | wide | 8.712% | 8.249% | 8.715% | 9.409% |
| s3_03494_01494_00494_512 | original | — | — | — | — |
| s3_03494_01494_00494_512 | wide | — | — | — | — |
| s3_04494_00994_01494_512 | original | 17.355% | 17.480% | 16.966% | 18.141% |
| s3_04494_00994_01494_512 | wide | 19.960% | 20.630% | 20.288% | 21.159% |
