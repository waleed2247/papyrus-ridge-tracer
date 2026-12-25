# Scroll 5 patch propagation results

The two cube IDs are abbreviated by their starting Z coordinate. Each task propagates a 224 × 224 surface from a 24-row starting band. The two directions can reuse the same mesh. See [methods and limits](PATCHES.md).

## Eligibility and support

| Cube | Missing or folded | Margin | Steep | Sparse competitors | Eligible |
|---|---|---|---|---|---|
| s5_06994_00994_04994_512 | 134 | 0 | 4 | 75 | 75 |
| s5_07994_01994_05494_512 | 106 | 0 | 0 | 0 | 22 |

| Group | Tasks | Zero paths | Path uses | Distinct seeds | Cue sites | Test sites | Assessable |
|---|---|---|---|---|---|---|---|
| All | 97 | 15 | 195 | 187 | 415365 | 4345600 | 3815196 |
| 06994 | 75 | 13 | 138 | 134 | 263282 | 3360000 | 2862119 |
| 07994 | 22 | 2 | 57 | 53 | 152083 | 985600 | 953077 |
| +Z | 47 | 6 | 90 | 85 | 203728 | 2105600 | 1864090 |
| +X | 50 | 9 | 105 | 103 | 211637 | 2240000 | 1951106 |

## Surface errors

Hit rates use all assessable positions pooled within each group. Sustained errors count the fraction of tracks with eight successive hits. Depth errors are absolute Y distances in voxels. Near means within six voxels of the target. MAE and near include all test sites. The final column uses just the far edge.

| Group | Method | Hits | Hit rate | Sustained | MAE | Near | End MAE |
|---|---|---|---|---|---|---|---|
| All | CT only | 1613429 | 42.290% | 78.33% | 13.916 | 34.41% | 26.522 |
| All | Initial tangent | 1464273 | 38.380% | 75.28% | 12.883 | 38.31% | 25.208 |
| All | Ridge offsets | 1495106 | 39.188% | 74.69% | 12.925 | 36.86% | 24.303 |
| All | Reflected offsets | 1497882 | 39.261% | 76.25% | 13.298 | 37.26% | 25.914 |
| 06994 | CT only | 1334421 | 46.624% | 80.52% | 13.509 | 33.78% | 24.604 |
| 06994 | Initial tangent | 1222770 | 42.723% | 77.52% | 12.577 | 37.48% | 23.316 |
| 06994 | Ridge offsets | 1254724 | 43.839% | 77.95% | 12.673 | 36.27% | 22.954 |
| 06994 | Reflected offsets | 1248408 | 43.618% | 78.33% | 12.869 | 36.44% | 23.692 |
| 07994 | CT only | 279008 | 29.274% | 70.86% | 15.304 | 36.56% | 33.060 |
| 07994 | Initial tangent | 241503 | 25.339% | 67.63% | 13.928 | 41.15% | 31.654 |
| 07994 | Ridge offsets | 240382 | 25.222% | 63.56% | 13.785 | 38.86% | 28.901 |
| 07994 | Reflected offsets | 249474 | 26.176% | 69.16% | 14.760 | 40.06% | 33.486 |
| +Z | CT only | 535258 | 28.714% | 62.71% | 8.588 | 49.14% | 14.409 |
| +Z | Initial tangent | 482897 | 25.905% | 60.27% | 8.309 | 51.82% | 14.783 |
| +Z | Ridge offsets | 488407 | 26.201% | 58.95% | 8.180 | 50.53% | 13.210 |
| +Z | Reflected offsets | 512491 | 27.493% | 61.41% | 8.843 | 50.20% | 15.530 |
| +X | CT only | 1078171 | 55.259% | 93.02% | 18.924 | 20.56% | 37.908 |
| +X | Initial tangent | 981376 | 50.298% | 89.39% | 17.183 | 25.62% | 35.007 |
| +X | Ridge offsets | 1006699 | 51.596% | 89.48% | 17.385 | 24.01% | 34.730 |
| +X | Reflected offsets | 985391 | 50.504% | 90.21% | 17.485 | 25.10% | 35.674 |

## Paired changes in competitor hits

Ridge offsets minus the named control, in percentage points. Negative values favor Ridge. The median and range use individual task rates. Better, tied and worse are task counts.

| Group | Control | Pooled Δ | Median Δ | Better | Tied | Worse | Range |
|---|---|---|---|---|---|---|---|
| All | CT only | -3.101 | -1.360 | 66 | 19 | 12 | -21.90 to +4.27 |
| All | Initial tangent | +0.808 | +0.000 | 35 | 18 | 44 | -15.08 to +19.26 |
| All | Reflected offsets | -0.073 | +0.000 | 43 | 18 | 36 | -18.76 to +22.24 |
| 06994 | CT only | -2.785 | -1.231 | 50 | 16 | 9 | -21.90 to +4.27 |
| 06994 | Initial tangent | +1.116 | +0.000 | 24 | 16 | 35 | -15.08 to +17.83 |
| 06994 | Reflected offsets | +0.221 | +0.000 | 32 | 16 | 27 | -18.76 to +17.86 |
| 07994 | CT only | -4.053 | -3.466 | 16 | 3 | 3 | -14.10 to +2.04 |
| 07994 | Initial tangent | -0.118 | -0.334 | 11 | 2 | 9 | -9.79 to +19.26 |
| 07994 | Reflected offsets | -0.954 | -0.257 | 11 | 2 | 9 | -15.47 to +22.24 |
| +Z | CT only | -2.513 | -1.231 | 31 | 9 | 7 | -12.73 to +4.27 |
| +Z | Initial tangent | +0.296 | +0.000 | 21 | 8 | 18 | -15.08 to +19.26 |
| +Z | Reflected offsets | -1.292 | -0.511 | 25 | 8 | 14 | -18.76 to +22.24 |
| +X | CT only | -3.663 | -2.164 | 35 | 10 | 5 | -21.90 to +3.00 |
| +X | Initial tangent | +1.298 | +0.197 | 14 | 10 | 26 | -7.09 to +17.83 |
| +X | Reflected offsets | +1.092 | +0.000 | 18 | 10 | 22 | -10.91 to +17.86 |
