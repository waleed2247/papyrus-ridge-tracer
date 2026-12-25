# Scroll 5 patch propagation with a wider CT neighborhood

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
| All | CT only | 865519 | 22.686% | 52.50% | 6.675 | 57.06% | 11.359 |
| All | Initial tangent | 801362 | 21.004% | 51.48% | 6.483 | 59.97% | 11.396 |
| All | Ridge offsets | 832748 | 21.827% | 51.85% | 6.545 | 57.64% | 10.847 |
| All | Reflected offsets | 873748 | 22.902% | 54.00% | 7.011 | 57.51% | 12.041 |
| 06994 | CT only | 844621 | 29.510% | 65.55% | 7.287 | 52.95% | 12.658 |
| 06994 | Initial tangent | 767977 | 26.832% | 62.51% | 6.994 | 56.15% | 12.257 |
| 06994 | Ridge offsets | 808633 | 28.253% | 64.32% | 7.092 | 53.96% | 12.070 |
| 06994 | Reflected offsets | 822371 | 28.733% | 64.41% | 7.406 | 54.08% | 12.673 |
| 07994 | CT only | 20898 | 2.193% | 8.02% | 4.590 | 71.06% | 6.928 |
| 07994 | Initial tangent | 33385 | 3.503% | 13.88% | 4.742 | 72.99% | 8.460 |
| 07994 | Ridge offsets | 24115 | 2.530% | 9.31% | 4.678 | 70.17% | 6.679 |
| 07994 | Reflected offsets | 51377 | 5.391% | 18.53% | 5.663 | 69.19% | 9.887 |
| +Z | CT only | 379212 | 20.343% | 51.30% | 6.141 | 61.34% | 10.637 |
| +Z | Initial tangent | 346335 | 18.579% | 50.84% | 6.035 | 64.11% | 10.870 |
| +Z | Ridge offsets | 369364 | 19.815% | 51.39% | 6.087 | 61.20% | 10.179 |
| +Z | Reflected offsets | 390078 | 20.926% | 53.09% | 6.643 | 61.22% | 11.414 |
| +X | CT only | 486307 | 24.925% | 53.63% | 7.178 | 53.03% | 12.038 |
| +X | Initial tangent | 455027 | 23.321% | 52.08% | 6.905 | 56.08% | 11.891 |
| +X | Ridge offsets | 463384 | 23.750% | 52.28% | 6.975 | 54.29% | 11.476 |
| +X | Reflected offsets | 483670 | 24.790% | 54.87% | 7.356 | 54.02% | 12.631 |

## Paired changes in competitor hits

Ridge offsets minus the named control, in percentage points. Negative values favor Ridge. The median and range use individual task rates. Better, tied and worse are task counts.

| Group | Control | Pooled Δ | Median Δ | Better | Tied | Worse | Range |
|---|---|---|---|---|---|---|---|
| All | CT only | -0.859 | +0.000 | 42 | 24 | 31 | -11.79 to +6.54 |
| All | Initial tangent | +0.823 | +0.000 | 35 | 22 | 40 | -8.94 to +14.88 |
| All | Reflected offsets | -1.075 | -0.031 | 49 | 21 | 27 | -20.49 to +14.89 |
| 06994 | CT only | -1.257 | +0.000 | 37 | 16 | 22 | -11.79 to +6.54 |
| 06994 | Initial tangent | +1.420 | +0.000 | 24 | 16 | 35 | -8.94 to +14.88 |
| 06994 | Reflected offsets | -0.480 | +0.000 | 33 | 16 | 26 | -20.49 to +14.89 |
| 07994 | CT only | +0.338 | +0.000 | 5 | 8 | 9 | -2.21 to +5.80 |
| 07994 | Initial tangent | -0.973 | -0.310 | 11 | 6 | 5 | -8.25 to +7.26 |
| 07994 | Reflected offsets | -2.860 | -1.605 | 16 | 5 | 1 | -12.41 to +6.95 |
| +Z | CT only | -0.528 | +0.000 | 20 | 9 | 18 | -9.54 to +5.80 |
| +Z | Initial tangent | +1.235 | +0.000 | 17 | 8 | 22 | -8.94 to +14.88 |
| +Z | Reflected offsets | -1.111 | -0.413 | 25 | 8 | 14 | -20.49 to +14.89 |
| +X | CT only | -1.175 | +0.000 | 22 | 15 | 13 | -11.79 to +6.54 |
| +X | Initial tangent | +0.428 | +0.000 | 18 | 14 | 18 | -8.25 to +10.48 |
| +X | Reflected offsets | -1.040 | +0.000 | 24 | 13 | 13 | -12.41 to +12.17 |
