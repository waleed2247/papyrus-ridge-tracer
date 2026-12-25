# Paired strip measurements

The same eligible directions are compared within a row. See [the protocol](STRIPS.md), [all policies](policies.csv), [individual trials](trials.csv) and [exclusions](inputs.csv).

## CT-ranked top 50, both directions

| Start | Scroll | Fits | CT alone | Straight | Integer | Refined | Avoided | Introduced | Half | Double | Uniform straight | Blend |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mesh | 3+5 | 231 | 33 | 11 | 23 | 24 | 17 | 8 | 26 | 21 | – | – |
| mesh | 3 | 200 | 25 | 11 | 18 | 18 | 13 | 6 | 21 | 15 | – | – |
| mesh | 5 | 31 | 8 | 0 | 5 | 6 | 4 | 2 | 5 | 6 | – | – |
| mesh | 1 | 124 | 18 | 6 | 19 | 19 | 6 | 7 | 19 | 21 | – | – |
| auto | 3+5 | 174 | 30 | 30 | 19 | 19 | 19 | 8 | 17 | 17 | 32 | 17 |
| auto | 3 | 150 | 23 | 20 | 13 | 13 | 14 | 4 | 12 | 12 | 21 | 9 |
| auto | 5 | 24 | 7 | 10 | 6 | 6 | 5 | 4 | 5 | 5 | 11 | 8 |
| auto | 1 | 95 | 18 | 12 | 14 | 15 | 8 | 5 | 14 | 14 | 14 | 11 |
| window | 3+5 | 211 | 29 | 26 | 31 | 31 | 13 | 15 | 28 | 31 | 27 | 19 |
| window | 3 | 171 | 20 | 18 | 22 | 22 | 10 | 12 | 20 | 23 | 19 | 12 |
| window | 5 | 40 | 9 | 8 | 9 | 9 | 3 | 3 | 8 | 8 | 8 | 7 |
| window | 1 | 263 | 41 | 29 | 44 | 42 | 8 | 9 | 41 | 44 | 29 | 30 |

## Fixed union of tasks

Use the indicated cue only when the seed is in that queue. Otherwise use CT alone. The CT queue uses refined cues. Geometry and mask use integer cues.

| Start | Scroll | Budget | Tasks | CT alone | Geometry | Mask | CT queue |
|---|---|---:|---:|---:|---:|---:|---:|
| mesh | 3+5 | 10 | 454 | 66 | 61 | 65 | 65 |
| mesh | 3+5 | 50 | 454 | 66 | 52 | 60 | 57 |
| mesh | 3 | 10 | 389 | 44 | 42 | 44 | 46 |
| mesh | 3 | 50 | 389 | 44 | 37 | 40 | 37 |
| mesh | 5 | 10 | 65 | 22 | 19 | 21 | 19 |
| mesh | 5 | 50 | 65 | 22 | 15 | 20 | 20 |
| mesh | 1 | 10 | 190 | 33 | 31 | 34 | 34 |
| mesh | 1 | 50 | 190 | 33 | 30 | 32 | 34 |
| auto | 3+5 | 10 | 358 | 65 | 61 | 67 | 65 |
| auto | 3+5 | 50 | 358 | 65 | 53 | 49 | 54 |
| auto | 3 | 10 | 303 | 43 | 42 | 43 | 44 |
| auto | 3 | 50 | 303 | 43 | 35 | 31 | 33 |
| auto | 5 | 10 | 55 | 22 | 19 | 24 | 21 |
| auto | 5 | 50 | 55 | 22 | 18 | 18 | 21 |
| auto | 1 | 10 | 141 | 23 | 23 | 24 | 23 |
| auto | 1 | 50 | 141 | 23 | 21 | 21 | 20 |

## Disagreement as a review flag

CT-ranked first 50. Remaining means unflagged. The flag never chooses a fit.

| Start | Scroll | Flags | Total | New jumps flagged | All new jumps | Remaining CT alone | Remaining refined |
|---|---|---:|---:|---:|---:|---:|---:|
| mesh | 3+5 | 124 | 231 | 7 | 8 | 3 | 4 |
| mesh | 3 | 109 | 200 | 5 | 6 | 3 | 4 |
| mesh | 5 | 15 | 31 | 2 | 2 | 0 | 0 |
| mesh | 1 | 42 | 124 | 7 | 7 | 3 | 3 |
| auto | 3+5 | 104 | 174 | 8 | 8 | 5 | 5 |
| auto | 3 | 89 | 150 | 4 | 4 | 3 | 3 |
| auto | 5 | 15 | 24 | 4 | 4 | 2 | 2 |
| auto | 1 | 30 | 95 | 5 | 5 | 3 | 3 |

## CT-ranked per cube

Only directions from the first 50 seeds are shown. Zero-fit cubes stay in the table.

| Cube | Mesh fits | Alone → refined | CT start fits | Alone → refined | Window fits | Alone → refined |
|---|---:|---:|---:|---:|---:|---:|
| s1_00497_01497_03997_256 | 23 | 7 → 5 | 13 | 3 → 1 | 39 | 10 → 11 |
| s1_00497_02497_02997_256 | 19 | 3 → 3 | 14 | 3 → 4 | 52 | 11 → 10 |
| s1_00997_02497_02997_256 | 23 | 1 → 3 | 19 | 2 → 2 | 56 | 6 → 7 |
| s1_08997_02997_02497_256 | 41 | 6 → 7 | 33 | 8 → 6 | 52 | 13 → 11 |
| s1_10997_02997_02997_256 | 18 | 1 → 1 | 16 | 2 → 2 | 64 | 1 → 3 |
| s3_00994_00494_01994_512 | 22 | 3 → 1 | 15 | 4 → 4 | 26 | 6 → 4 |
| s3_00994_01994_00494_512 | 30 | 5 → 3 | 26 | 1 → 2 | 23 | 0 → 1 |
| s3_00994_02494_01494_512 | 10 | 1 → 0 | 8 | 3 → 1 | 4 | 0 → 1 |
| s3_01994_01494_00994_512 | 29 | 4 → 4 | 26 | 4 → 2 | 25 | 2 → 1 |
| s3_01994_01994_01494_512 | 29 | 4 → 2 | 16 | 1 → 0 | 24 | 2 → 3 |
| s3_02994_02494_01994_512 | 27 | 4 → 4 | 20 | 5 → 3 | 27 | 4 → 4 |
| s3_03494_01494_00494_512 | 31 | 2 → 3 | 23 | 3 → 1 | 27 | 4 → 5 |
| s3_04494_00994_01494_512 | 22 | 2 → 1 | 16 | 2 → 0 | 15 | 2 → 3 |
| s5_03997_01497_03997_256 | 0 | 0 → 0 | 0 | 0 → 0 | 0 | 0 → 0 |
| s5_06994_00994_04994_512 | 13 | 4 → 4 | 9 | 3 → 3 | 15 | 6 → 6 |
| s5_07994_01994_05494_512 | 18 | 4 → 2 | 15 | 4 → 3 | 25 | 3 → 3 |
| s5_13497_01497_02497_256 | 0 | 0 → 0 | 0 | 0 → 0 | 0 | 0 → 0 |
