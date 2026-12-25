# Checks on the starting-band choice

Read [the design and interpretation](CHOICE_GUARD.md) before using these numbers. Base uses narrow regression. Band uses the lowest pilot MAE. Guard reverts to base unless all four transverse blocks favor the same candidate over base. Close and first show pooled hits on sites with a 12–15 Y gap and on the first 50 test rows, respectively.

| Pool | Rule | Tasks | Hits | Sustained | MAE | Near | End MAE | Close | First |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | base | 298 | 23.775% | 56.665% | 12.997 | 38.773% | 23.162 | 36.788% | 5.630% |
| All | band | 298 | 16.043% | 43.440% | 10.076 | 49.091% | 17.015 | 25.108% | 3.002% |
| All | guard | 298 | 18.582% | 48.315% | 11.135 | 45.274% | 19.199 | 29.435% | 3.991% |
| S3 | base | 201 | 14.597% | 46.209% | 12.554 | 40.879% | 21.540 | 21.204% | 4.280% |
| S3 | band | 201 | 12.637% | 39.657% | 11.628 | 45.006% | 19.444 | 19.432% | 3.262% |
| S3 | guard | 201 | 14.074% | 43.923% | 12.279 | 41.897% | 20.634 | 21.660% | 4.036% |
| S5 | base | 97 | 42.290% | 78.332% | 13.916 | 34.408% | 26.522 | 46.741% | 8.376% |
| S5 | band | 97 | 22.915% | 51.279% | 6.861 | 57.554% | 11.982 | 28.733% | 2.474% |
| S5 | guard | 97 | 27.676% | 57.414% | 8.764 | 52.270% | 16.225 | 34.400% | 3.899% |
| S3 sensitivity | base | 191 | 14.139% | 45.589% | 12.381 | 41.417% | 21.021 | 21.405% | 4.261% |
| S3 sensitivity | band | 191 | 12.655% | 39.690% | 11.595 | 45.398% | 19.238 | 19.758% | 3.270% |
| S3 sensitivity | guard | 191 | 13.816% | 43.635% | 12.179 | 42.370% | 20.286 | 21.908% | 3.995% |

## Paired increases over base

Better, equal and worse refer to the number of hits per task. Both counts increases in hits and MAE together. Hit increases are in percentage points (pp). The median uses only increases, the maxima cover all tasks. MAE increases are in Y voxels.

| Pool | Rule | Better | Equal | Worse | MAE worse | Both | ≥5 pp | ≥10 pp | Median pp | Max pp | Max MAE rise |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | band | 192 | 52 | 54 | 52 | 31 | 17 | 9 | 2.95 | 39.36 | 16.80 |
| All | guard | 97 | 182 | 19 | 19 | 13 | 7 | 3 | 3.54 | 39.36 | 10.80 |
| S3 | band | 112 | 43 | 46 | 49 | 29 | 15 | 9 | 3.12 | 39.36 | 16.80 |
| S3 | guard | 43 | 143 | 15 | 17 | 12 | 6 | 3 | 3.64 | 39.36 | 10.80 |
| S5 | band | 80 | 9 | 8 | 3 | 2 | 2 | 0 | 2.15 | 8.37 | 0.90 |
| S5 | guard | 54 | 39 | 4 | 2 | 1 | 1 | 0 | 1.83 | 8.37 | 0.85 |
| S3 sensitivity | band | 105 | 42 | 44 | 47 | 28 | 15 | 9 | 3.01 | 39.36 | 16.80 |
| S3 sensitivity | guard | 40 | 138 | 13 | 16 | 11 | 6 | 3 | 4.35 | 39.36 | 10.80 |

## How much did the guard change?

A switch is any departure from base. Compare the retained and reverted switches with the original band decisions on those same tasks. The random control keeps exactly as many switches as the guard, uniformly among all band switches within each scroll. Expected counts and pooled hit rates follow by linearity with a fixed denominator.

| Scroll | All | Band switches | Kept | Reverted | Kept better | Kept worse | Reverted better | Reverted worse | Random better | Random worse | Random hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S3 | 201 | 170 | 63 | 107 | 43 | 15 | 69 | 31 | 41.51 | 17.05 | 13.870% |
| S5 | 97 | 92 | 62 | 30 | 54 | 4 | 26 | 4 | 53.91 | 5.39 | 29.233% |

| Subset | Rule | Tasks | Hits | Sustained | MAE | Near | End MAE | Close | First |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S3 kept | base | 63 | 14.820% | 45.096% | 12.292 | 41.954% | 20.932 | 23.327% | 4.183% |
| S3 kept | band | 63 | 13.154% | 37.805% | 11.415 | 45.201% | 18.042 | 24.830% | 3.419% |
| S3 reverted | base | 107 | 13.707% | 44.555% | 12.019 | 42.145% | 21.028 | 19.528% | 3.457% |
| S3 reverted | band | 107 | 11.041% | 36.540% | 10.796 | 47.986% | 18.791 | 15.448% | 2.014% |
| S5 kept | base | 62 | 44.375% | 79.097% | 14.709 | 30.612% | 27.500 | 47.536% | 10.069% |
| S5 kept | band | 62 | 21.259% | 46.371% | 6.649 | 58.557% | 11.392 | 26.635% | 2.858% |
| S5 reverted | base | 30 | 40.932% | 81.518% | 13.483 | 38.915% | 27.587 | 47.528% | 5.962% |
| S5 reverted | band | 30 | 26.005% | 61.682% | 7.329 | 56.000% | 13.868 | 31.453% | 1.612% |

## Where the losses occur

Counts cover all eligible tasks by cube and direction. The three site columns are denominators shared by all policies. Close tasks have at least one close site.

| Cube | Axis | Tasks | Visible | Close sites | Close tasks | First sites | Band worse | Guard worse | Band MAE worse | Guard MAE worse | Band max pp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| s3_00994_00494_01994_512 | x | 5 | 194980 | 19061 | 4 | 46034 | 0 | 0 | 0 | 0 | 0.00 |
| s3_00994_00494_01994_512 | z | 5 | 192850 | 15616 | 4 | 51427 | 2 | 2 | 2 | 1 | 3.64 |
| s3_00994_02494_01494_512 | x | 22 | 752380 | 70385 | 20 | 198987 | 4 | 1 | 7 | 2 | 4.35 |
| s3_00994_02494_01494_512 | z | 22 | 771759 | 70318 | 20 | 172987 | 4 | 1 | 4 | 2 | 19.06 |
| s3_01994_01494_00994_512 | x | 3 | 105904 | 2058 | 3 | 24325 | 1 | 0 | 0 | 0 | 5.26 |
| s3_01994_01494_00994_512 | z | 3 | 107810 | 1314 | 3 | 25668 | 1 | 1 | 1 | 1 | 1.06 |
| s3_01994_01994_01494_512 | x | 8 | 317091 | 29454 | 8 | 79993 | 2 | 0 | 2 | 0 | 1.39 |
| s3_01994_01994_01494_512 | z | 8 | 323731 | 27491 | 8 | 71304 | 0 | 0 | 0 | 0 | 0.00 |
| s3_02994_02494_01994_512 | x | 29 | 1224057 | 150979 | 25 | 314078 | 3 | 1 | 1 | 0 | 2.27 |
| s3_02994_02494_01994_512 | z | 29 | 1230375 | 155428 | 25 | 306521 | 5 | 2 | 8 | 3 | 39.36 |
| s3_04494_00994_01494_512 | x | 33 | 1227937 | 154469 | 32 | 294932 | 9 | 3 | 10 | 5 | 7.53 |
| s3_04494_00994_01494_512 | z | 34 | 1247470 | 153352 | 33 | 299645 | 15 | 4 | 14 | 3 | 21.67 |
| s5_06994_00994_04994_512 | x | 39 | 1475685 | 616572 | 39 | 343652 | 3 | 1 | 0 | 0 | 8.37 |
| s5_06994_00994_04994_512 | z | 36 | 1386434 | 590876 | 36 | 348707 | 3 | 2 | 0 | 0 | 5.41 |
| s5_07994_01994_05494_512 | x | 11 | 475421 | 57100 | 6 | 119496 | 0 | 0 | 0 | 0 | -25.07 |
| s5_07994_01994_05494_512 | z | 11 | 477656 | 66266 | 10 | 115334 | 2 | 1 | 3 | 2 | 1.48 |

## Worst extensions

Union of the top five band increases in hit percentage and in MAE. The final column says whether the guard kept the band switch.

| Cube | Z0 | X0 | Axis | ID | Band | Base hits | Band hits | Δ pp | Δ MAE | Kept |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| s3_02994_02494_01994_512 | 32 | 256 | z | 17 | wide_principal | 5.917% | 45.277% | +39.359 | +3.732 | yes |
| s3_04494_00994_01494_512 | 32 | 256 | z | 11 | narrow_principal | 19.035% | 40.704% | +21.669 | +11.445 | no |
| s3_00994_02494_01494_512 | 256 | 32 | z | 10 | wide_principal | 32.209% | 51.272% | +19.063 | -2.008 | no |
| s3_02994_02494_01994_512 | 32 | 32 | z | 15 | wide_principal | 5.517% | 20.941% | +15.424 | +4.885 | no |
| s3_04494_00994_01494_512 | 32 | 256 | z | 10 | wide_principal | 20.228% | 35.607% | +15.378 | +10.800 | yes |
| s3_00994_02494_01494_512 | 32 | 32 | z | 9 | wide_principal | 45.378% | 39.086% | -6.292 | +16.796 | no |
| s3_04494_00994_01494_512 | 32 | 32 | z | 8 | wide_principal | 20.546% | 26.736% | +6.190 | +8.872 | yes |
