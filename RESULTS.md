# Full benchmark

ScrollGT v3 at a two-voxel tolerance. Each pair gives raw / merge-penalized expected run length in voxels. Higher is better. Entries are arithmetic means within one size, scroll and mask-training split, rounded only for display. Event columns are mean counts per cube. A double win requires both scores to exceed the original 26-connected components on the same cube.

Primary and cross-scroll masks were in the mask model’s training set. Held-out masks were outside it. All annotations are public. The tracer development stages are listed separately in [the case table](scores/comparison.csv).

## 256³ cubes

| Split | n | Method | Raw / penalized ERL | Splits | Merge events | Merged IDs | Coverage | Precision | Double wins |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| S1 primary | 5 | Components | 163.740 / 43.794 | 198.80 | 73.00 | 20.40 | 0.8354 | 0.2698 | – |
| S1 primary | 5 | Loomline | 145.930 / 94.916 | 326.60 | 59.20 | 44.40 | 0.8354 | 0.2698 | 0 |
| S1 primary | 5 | Ridge v2.1 | 144.236 / 101.198 | 358.40 | 54.00 | 43.00 | 0.8354 | 0.2698 | 0 |
| S1 primary | 5 | Repair | 166.092 / 51.066 | 194.80 | 67.60 | 21.00 | 0.8369 | 0.2685 | 5 |
| S1 primary | 5 | Archived v2 | 144.214 / 101.222 | 358.20 | 54.00 | 42.80 | 0.8354 | 0.2698 | 0 |
| S5 cross scroll | 3 | Components | 162.033 / 48.863 | 169.00 | 70.00 | 14.33 | 0.8657 | 0.2737 | – |
| S5 cross scroll | 3 | Loomline | 149.603 / 111.370 | 254.67 | 51.33 | 33.67 | 0.8657 | 0.2737 | 0 |
| S5 cross scroll | 3 | Ridge v2.1 | 138.500 / 108.877 | 327.67 | 48.00 | 39.67 | 0.8657 | 0.2737 | 0 |
| S5 cross scroll | 3 | Repair | 163.183 / 54.680 | 167.67 | 65.67 | 17.00 | 0.8681 | 0.2719 | 3 |
| S5 cross scroll | 3 | Archived v2 | 138.500 / 108.877 | 327.67 | 48.00 | 39.67 | 0.8657 | 0.2737 | 0 |
| S5 held out | 2 | Components | 47.330 / 4.245 | 621.00 | 203.50 | 48.50 | 0.5859 | 0.1597 | – |
| S5 held out | 2 | Loomline | 34.340 / 11.090 | 959.50 | 251.00 | 148.50 | 0.5859 | 0.1597 | 0 |
| S5 held out | 2 | Ridge v2.1 | 28.070 / 13.235 | 1293.50 | 214.00 | 158.50 | 0.5859 | 0.1597 | 0 |
| S5 held out | 2 | Repair | 45.715 / 6.625 | 642.00 | 209.50 | 54.00 | 0.5878 | 0.1562 | 0 |
| S5 held out | 2 | Archived v2 | 28.070 / 13.235 | 1293.50 | 214.00 | 158.50 | 0.5859 | 0.1597 | 0 |

### Repair controls

The middle two columns are [diagnostic rescoring](REPAIR.md). The end columns use ScrollGT values. Added volume is the total number of inferred voxels divided by total input foreground for that group.

| Split | Original components | Repair IDs on input | Components on repaired mask | Full Repair | Added volume |
|---|---:|---:|---:|---:|---:|
| S1 primary | 163.740 / 43.794 | 163.730 / 50.842 | 166.122 / 42.234 | 166.092 / 51.066 | 0.89% |
| S5 cross scroll | 162.033 / 48.863 | 161.830 / 54.410 | 163.920 / 48.697 | 163.183 / 54.680 | 1.16% |
| S5 held out | 47.330 / 4.245 | 45.420 / 6.600 | 47.750 / 3.755 | 45.715 / 6.625 | 3.31% |

### Ridge review paths

These [annotation comparisons](review/GEOMETRY.md) ask whether both endpoints and at least 90% of path samples agree with one reference fiber. Counts pool suggestions within a group. Only the last two columns exclude unmatched suggestions. The two radii are separate from the official ERLs.

| Split | Radius | Geometry | Longest | All candidates | Geometry in pairs | Span-matched controls |
|---|---:|---:|---:|---:|---:|---:|
| S1 primary | 2 | 7 / 50 | 0 / 50 | 37 / 1145 | 7 / 50 | 0 / 50 |
| S1 primary | 4 | 32 / 50 | 26 / 50 | 350 / 1145 | 32 / 50 | 23 / 50 |
| S5 cross scroll | 2 | 3 / 30 | 1 / 30 | 26 / 690 | 3 / 30 | 1 / 30 |
| S5 cross scroll | 4 | 19 / 30 | 16 / 30 | 227 / 690 | 19 / 30 | 16 / 30 |
| S5 held out | 2 | 3 / 20 | 0 / 20 | 29 / 525 | 3 / 18 | 0 / 18 |
| S5 held out | 4 | 8 / 20 | 7 / 20 | 134 / 525 | 8 / 18 | 2 / 18 |

### Individual scorecards

| Target | Split | Original components | Loomline | Ridge v2.1 | Repair | Archived v2 |
|---|---|---:|---:|---:|---:|---:|
| s1_00497_01497_03997_256 | S1 primary | 183.97 / 34.04 | 153.53 / 103.11 | [140.36 / 103.63](scores/ridge/fibers_s1_00497_01497_03997_256.json) | [184.13 / 46.32](scores/repair/fibers_s1_00497_01497_03997_256.json) | [140.36 / 103.63](scores/archive/fibers_s1_00497_01497_03997_256.json) |
| s1_00497_02497_02997_256 | S1 primary | 160.98 / 37.19 | 143.71 / 79.44 | [144.35 / 83.39](scores/ridge/fibers_s1_00497_02497_02997_256.json) | [164.09 / 44.89](scores/repair/fibers_s1_00497_02497_02997_256.json) | [144.35 / 83.39](scores/archive/fibers_s1_00497_02497_02997_256.json) |
| s1_00997_02497_02997_256 | S1 primary | 169.31 / 50.02 | 156.54 / 101.10 | [153.61 / 107.95](scores/ridge/fibers_s1_00997_02497_02997_256.json) | [170.64 / 54.31](scores/repair/fibers_s1_00997_02497_02997_256.json) | [153.61 / 107.95](scores/archive/fibers_s1_00997_02497_02997_256.json) |
| s1_08997_02997_02497_256 | S1 primary | 132.73 / 47.92 | 122.22 / 69.13 | [124.04 / 75.00](scores/ridge/fibers_s1_08997_02997_02497_256.json) | [136.97 / 56.46](scores/repair/fibers_s1_08997_02997_02497_256.json) | [123.93 / 75.12](scores/archive/fibers_s1_08997_02997_02497_256.json) |
| s1_10997_02997_02997_256 | S1 primary | 171.71 / 49.80 | 153.65 / 121.80 | [158.82 / 136.02](scores/ridge/fibers_s1_10997_02997_02997_256.json) | [174.63 / 53.35](scores/repair/fibers_s1_10997_02997_02997_256.json) | [158.82 / 136.02](scores/archive/fibers_s1_10997_02997_02997_256.json) |
| s5_03997_01497_03997_256 | S5 cross scroll | 157.94 / 46.95 | 146.82 / 138.96 | [135.56 / 126.69](scores/ridge/fibers_s5_03997_01497_03997_256.json) | [158.83 / 50.87](scores/repair/fibers_s5_03997_01497_03997_256.json) | [135.56 / 126.69](scores/archive/fibers_s5_03997_01497_03997_256.json) |
| s5_07997_02997_05497_256 | S5 cross scroll | 187.17 / 79.76 | 179.71 / 144.08 | [174.63 / 146.59](scores/ridge/fibers_s5_07997_02997_05497_256.json) | [187.39 / 91.68](scores/repair/fibers_s5_07997_02997_05497_256.json) | [174.63 / 146.59](scores/archive/fibers_s5_07997_02997_05497_256.json) |
| s5_14997_01497_01497_256 | S5 cross scroll | 140.99 / 19.88 | 122.28 / 51.07 | [105.31 / 53.35](scores/ridge/fibers_s5_14997_01497_01497_256.json) | [143.33 / 21.49](scores/repair/fibers_s5_14997_01497_01497_256.json) | [105.31 / 53.35](scores/archive/fibers_s5_14997_01497_01497_256.json) |
| s5_13497_01497_02497_256 | S5 held out | 53.29 / 4.73 | 38.57 / 12.16 | [33.77 / 15.74](scores/ridge/fibers_s5_13497_01497_02497_256.json) | [50.13 / 7.71](scores/repair/fibers_s5_13497_01497_02497_256.json) | [33.77 / 15.74](scores/archive/fibers_s5_13497_01497_02497_256.json) |
| s5_16997_03997_04497_256 | S5 held out | 41.37 / 3.76 | 30.11 / 10.02 | [22.37 / 10.73](scores/ridge/fibers_s5_16997_03997_04497_256.json) | [41.30 / 5.54](scores/repair/fibers_s5_16997_03997_04497_256.json) | [22.37 / 10.73](scores/archive/fibers_s5_16997_03997_04497_256.json) |

## 512³ cubes

| Split | n | Method | Raw / penalized ERL | Splits | Merge events | Merged IDs | Coverage | Precision | Double wins |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| S5 cross scroll | 3 | Components | 232.737 / 12.140 | 2506.67 | 490.67 | 36.33 | 0.8412 | 0.2571 | – |
| S5 cross scroll | 3 | Loomline | 189.077 / 92.470 | 3889.67 | 645.00 | 414.00 | 0.8412 | 0.2571 | 0 |
| S5 cross scroll | 3 | Ridge v2.1 | 183.567 / 102.870 | 4681.00 | 567.33 | 416.00 | 0.8412 | 0.2571 | 0 |
| S5 cross scroll | 3 | Repair | 237.673 / 13.753 | 2460.33 | 491.67 | 43.00 | 0.8446 | 0.2553 | 3 |
| S5 cross scroll | 3 | Archived v2 | 183.573 / 102.870 | 4680.33 | 566.67 | 415.33 | 0.8412 | 0.2571 | 0 |
| S3 held out | 8 | Components | 198.642 / 15.390 | 2771.75 | 666.75 | 88.38 | 0.8266 | 0.2476 | – |
| S3 held out | 8 | Loomline | 145.200 / 63.559 | 5322.50 | 1103.75 | 680.25 | 0.8266 | 0.2476 | 0 |
| S3 held out | 8 | Ridge v2.1 | 121.730 / 68.784 | 7363.75 | 954.75 | 702.62 | 0.8266 | 0.2476 | 0 |
| S3 held out | 8 | Repair | 202.324 / 19.028 | 2823.38 | 687.00 | 120.00 | 0.8304 | 0.2437 | 7 |
| S3 held out | 8 | Archived v2 | 121.730 / 68.784 | 7363.38 | 954.38 | 702.25 | 0.8266 | 0.2476 | 0 |

### Repair controls

The middle two columns are [diagnostic rescoring](REPAIR.md). The end columns use ScrollGT values. Added volume is the total number of inferred voxels divided by total input foreground for that group.

| Split | Original components | Repair IDs on input | Components on repaired mask | Full Repair | Added volume |
|---|---:|---:|---:|---:|---:|
| S5 cross scroll | 232.737 / 12.140 | 232.647 / 13.633 | 237.987 / 10.427 | 237.673 / 13.753 | 1.56% |
| S3 held out | 198.642 / 15.390 | 195.724 / 18.630 | 205.928 / 11.948 | 202.324 / 19.028 | 2.88% |

### Ridge review paths

These [annotation comparisons](review/GEOMETRY.md) ask whether both endpoints and at least 90% of path samples agree with one reference fiber. Counts pool suggestions within a group. Only the last two columns exclude unmatched suggestions. The two radii are separate from the official ERLs.

| Split | Radius | Geometry | Longest | All candidates | Geometry in pairs | Span-matched controls |
|---|---:|---:|---:|---:|---:|---:|
| S5 cross scroll | 2 | 2 / 30 | 0 / 30 | 135 / 6668 | 2 / 30 | 1 / 30 |
| S5 cross scroll | 4 | 21 / 30 | 15 / 30 | 1806 / 6668 | 21 / 30 | 8 / 30 |
| S3 held out | 2 | 33 / 80 | 11 / 80 | 2478 / 22659 | 33 / 80 | 12 / 80 |
| S3 held out | 4 | 66 / 80 | 55 / 80 | 9151 / 22659 | 66 / 80 | 40 / 80 |

### Individual scorecards

| Target | Split | Original components | Loomline | Ridge v2.1 | Repair | Archived v2 |
|---|---|---:|---:|---:|---:|---:|
| s5_06494_01994_03994_512 | S5 cross scroll | 286.00 / 13.85 | 236.61 / 131.78 | [232.01 / 150.53](scores/ridge/fibers_s5_06494_01994_03994_512.json) | [292.37 / 16.06](scores/repair/fibers_s5_06494_01994_03994_512.json) | [232.03 / 150.53](scores/archive/fibers_s5_06494_01994_03994_512.json) |
| s5_06994_00994_04994_512 | S5 cross scroll | 199.38 / 8.57 | 150.21 / 54.61 | [144.34 / 63.68](scores/ridge/fibers_s5_06994_00994_04994_512.json) | [204.58 / 9.89](scores/repair/fibers_s5_06994_00994_04994_512.json) | [144.34 / 63.68](scores/archive/fibers_s5_06994_00994_04994_512.json) |
| s5_07994_01994_05494_512 | S5 cross scroll | 212.83 / 14.00 | 180.41 / 91.02 | [174.35 / 94.40](scores/ridge/fibers_s5_07994_01994_05494_512.json) | [216.07 / 15.31](scores/repair/fibers_s5_07994_01994_05494_512.json) | [174.35 / 94.40](scores/archive/fibers_s5_07994_01994_05494_512.json) |
| s3_00994_00494_01994_512 | S3 held out | 187.41 / 15.26 | 139.12 / 67.22 | [110.94 / 66.02](scores/ridge/fibers_s3_00994_00494_01994_512.json) | [186.67 / 15.03](scores/repair/fibers_s3_00994_00494_01994_512.json) | [110.94 / 66.02](scores/archive/fibers_s3_00994_00494_01994_512.json) |
| s3_00994_01994_00494_512 | S3 held out | 200.48 / 23.81 | 152.57 / 58.61 | [125.62 / 66.72](scores/ridge/fibers_s3_00994_01994_00494_512.json) | [203.43 / 26.89](scores/repair/fibers_s3_00994_01994_00494_512.json) | [125.62 / 66.72](scores/archive/fibers_s3_00994_01994_00494_512.json) |
| s3_00994_02494_01494_512 | S3 held out | 175.80 / 6.24 | 113.14 / 33.98 | [96.23 / 44.36](scores/ridge/fibers_s3_00994_02494_01494_512.json) | [176.69 / 7.54](scores/repair/fibers_s3_00994_02494_01494_512.json) | [96.23 / 44.36](scores/archive/fibers_s3_00994_02494_01494_512.json) |
| s3_01994_01494_00994_512 | S3 held out | 195.64 / 15.48 | 135.00 / 71.35 | [101.04 / 71.69](scores/ridge/fibers_s3_01994_01494_00994_512.json) | [199.60 / 20.01](scores/repair/fibers_s3_01994_01494_00994_512.json) | [101.04 / 71.69](scores/archive/fibers_s3_01994_01494_00994_512.json) |
| s3_01994_01994_01494_512 | S3 held out | 192.39 / 12.99 | 132.05 / 74.29 | [115.82 / 72.33](scores/ridge/fibers_s3_01994_01994_01494_512.json) | [193.55 / 17.45](scores/repair/fibers_s3_01994_01994_01494_512.json) | [115.82 / 72.33](scores/archive/fibers_s3_01994_01994_01494_512.json) |
| s3_02994_02494_01994_512 | S3 held out | 266.75 / 14.83 | 215.20 / 108.12 | [184.98 / 114.05](scores/ridge/fibers_s3_02994_02494_01994_512.json) | [276.53 / 25.13](scores/repair/fibers_s3_02994_02494_01994_512.json) | [184.98 / 114.05](scores/archive/fibers_s3_02994_02494_01994_512.json) |
| s3_03494_01494_00494_512 | S3 held out | 158.40 / 25.93 | 126.08 / 39.25 | [111.65 / 54.00](scores/ridge/fibers_s3_03494_01494_00494_512.json) | [165.47 / 30.14](scores/repair/fibers_s3_03494_01494_00494_512.json) | [111.65 / 54.00](scores/archive/fibers_s3_03494_01494_00494_512.json) |
| s3_04494_00994_01494_512 | S3 held out | 212.27 / 8.58 | 148.44 / 55.65 | [127.56 / 61.10](scores/ridge/fibers_s3_04494_00994_01494_512.json) | [216.65 / 10.03](scores/repair/fibers_s3_04494_00994_01494_512.json) | [127.56 / 61.10](scores/archive/fibers_s3_04494_00994_01494_512.json) |

The [CSV](scores/comparison.csv) reports each method, including voxel precision, coverage, number of predicted IDs and added volume. [Review counts](scores/review.json) also include the stronger requirement that every sample match, path spans and the number of large component boxes skipped. [Control results](scores/ablation.json) give per-cube values. [Resource logs](scores/resources.csv) cover prediction in a shared CPU environment, excluding scoring.
