# Bridge review simulation on ten public 256³ cubes

This exploratory study gives a simulated reviewer access to the very annotations used for scoring. It measures the effect of a particular decision rule with privileged information. It cannot estimate human performance, the maximum possible score, or the performance of a deployable predictor. **Exclude simulated selections from leaderboards.**

Both ERLs are in voxels, raw / merge-penalized, under ScrollGT scoring version 3 with a two-voxel tolerance. Queue sizes and voxel and event counts are totals. ERL, coverage and precision are unweighted means of the published-precision per-cube metrics.

## What changed

The annotation rule approved 26 of 98 candidates. Compared with approving the entire short queue, it added 67.0% fewer voxels. Mean penalized ERL changed by +0.233 voxels. When the control approved the same number of links per cube, that difference shrank to +0.006 voxels. Against this matched control, the filter changed mean raw ERL by +0.769 voxels, avoiding 23 splits while adding 1,254 more voxels. The comparison gives little evidence that this filter consistently improves penalized ERL beyond the effect of accepting fewer candidates.

## Same queue, different decisions

The first contrast compares the same first ten eligible candidates per cube, or fewer if the queue ends. Approve first k uses the same approval count as the simulated filter on each cube, taking candidates in their original order. Counts show cubes higher / tied / lower. The all-candidate control comes from the Guarded scorecards.

| Contrast | Δ raw | Raw counts | Δ penalized | Penalized counts | Δ merges | Δ splits | Δ voxels |
|---|---|---|---|---|---|---|---|
| Filter first ten − Approve first ten | -0.033 | 0 / 7 / 3 | +0.233 | 5 / 5 / 0 | -3 | -2 | -15229 |
| Filter first ten − Approve first k | +0.769 | 9 / 1 / 0 | +0.006 | 4 / 1 / 5 | -5 | -23 | 1254 |
| Filter first ten − No bridges | +1.127 | 9 / 1 / 0 | +0.049 | 5 / 1 / 4 | -5 | -32 | 7495 |
| Approve first ten − No bridges | +1.160 | 9 / 1 / 0 | -0.184 | 2 / 1 / 7 | -2 | -30 | 22724 |
| Filter all − Approve all | -0.341 | 0 / 4 / 6 | +0.506 | 8 / 2 / 0 | -5 | 9 | -50688 |
| Filter all − No bridges | +1.380 | 10 / 0 / 0 | -0.021 | 5 / 0 / 5 | -8 | -47 | 10510 |
| Approve all − No bridges | +1.721 | 10 / 0 / 0 | -0.527 | 1 / 0 / 9 | -3 | -56 | 61198 |

## All ten cubes

| Policy | Offered | Approved | Added voxels | Raw / penalized | Splits | Merges | Merged IDs | Coverage | Precision |
|---|---|---|---|---|---|---|---|---|---|
| No bridges | 0 | 0 | 0 | 139.015 / 44.133 | 2835 | 955 | 294 | 0.79457 | 0.24896 |
| Approve first ten | 98 | 98 | 22724 | 140.175 / 43.949 | 2805 | 953 | 287 | 0.79532 | 0.24869 |
| Filter first ten | 98 | 26 | 7495 | 140.142 / 44.182 | 2803 | 950 | 291 | 0.79509 | 0.24907 |
| Approve first k | 98 | 26 | 6241 | 139.373 / 44.176 | 2826 | 955 | 292 | 0.79470 | 0.24892 |
| Approve all | 249 | 249 | 61198 | 140.736 / 43.606 | 2779 | 952 | 267 | 0.79577 | 0.24821 |
| Filter all | 249 | 36 | 10510 | 140.395 / 44.112 | 2788 | 947 | 286 | 0.79530 | 0.24909 |

## Individual cubes

The two fractions are simulated approvals / candidates offered for each queue length.

| Cube | Split | First ten | Full queue | No bridges | Approve first ten | Filter first ten | Approve first k | Approve all | Filter all |
|---|---|---|---|---|---|---|---|---|---|
| s1_00497_01497_03997_256 | primary | 2/10 | 2/13 | 183.97 / 50.26 | 184.08 / 49.15 | 184.08 / 50.37 | 183.97 / 50.26 | 184.08 / 49.15 | 184.08 / 50.37 |
| s1_00497_02497_02997_256 | primary | 6/9 | 6/9 | 160.94 / 45.11 | 164.09 / 44.89 | 164.06 / 44.90 | 162.55 / 44.91 | 164.09 / 44.89 | 164.06 / 44.90 |
| s1_00997_02497_02997_256 | primary | 3/10 | 3/11 | 169.07 / 54.89 | 170.61 / 54.57 | 170.61 / 54.57 | 169.95 / 54.76 | 170.61 / 54.57 | 170.61 / 54.57 |
| s1_08997_02997_02497_256 | primary | 5/10 | 7/16 | 132.55 / 57.41 | 133.95 / 57.27 | 133.95 / 57.88 | 132.63 / 57.44 | 135.63 / 56.23 | 134.23 / 57.77 |
| s1_10997_02997_02997_256 | primary | 2/9 | 2/9 | 171.71 / 53.58 | 174.63 / 53.35 | 174.63 / 53.35 | 171.71 / 53.58 | 174.63 / 53.35 | 174.63 / 53.35 |
| s5_03997_01497_03997_256 | cross_scroll | 0/10 | 1/15 | 157.90 / 51.96 | 157.90 / 51.96 | 157.90 / 51.96 | 157.90 / 51.96 | 158.83 / 51.38 | 158.83 / 51.43 |
| s5_07997_02997_05497_256 | cross_scroll | 1/10 | 1/11 | 186.78 / 91.82 | 187.19 / 91.49 | 186.91 / 91.94 | 186.78 / 91.82 | 187.19 / 91.49 | 186.91 / 91.94 |
| s5_13497_01497_02497_256 | held_out | 2/10 | 5/76 | 48.03 / 8.95 | 48.17 / 8.85 | 48.17 / 8.85 | 48.03 / 8.95 | 49.37 / 8.31 | 48.43 / 8.85 |
| s5_14997_01497_01497_256 | cross_scroll | 4/10 | 6/19 | 138.93 / 20.68 | 140.85 / 21.28 | 140.83 / 21.32 | 139.94 / 21.41 | 141.65 / 21.15 | 141.62 / 21.26 |
| s5_16997_03997_04497_256 | held_out | 1/10 | 3/70 | 40.27 / 6.67 | 40.28 / 6.68 | 40.28 / 6.68 | 40.27 / 6.67 | 41.28 / 5.54 | 40.55 / 6.68 |

## Primary (5 cubes)

| Policy | Offered | Approved | Added voxels | Raw / penalized | Splits | Merges | Merged IDs | Coverage | Precision |
|---|---|---|---|---|---|---|---|---|---|
| No bridges | 0 | 0 | 0 | 163.648 / 52.250 | 1003 | 338 | 109 | 0.83538 | 0.26982 |
| Approve first ten | 48 | 48 | 13584 | 165.472 / 51.846 | 983 | 337 | 107 | 0.83638 | 0.26964 |
| Filter first ten | 48 | 18 | 6046 | 165.466 / 52.214 | 981 | 335 | 108 | 0.83634 | 0.27002 |
| Approve first k | 48 | 18 | 5103 | 164.162 / 52.190 | 995 | 338 | 109 | 0.83560 | 0.26976 |
| Approve all | 58 | 58 | 16684 | 165.808 / 51.638 | 980 | 337 | 107 | 0.83648 | 0.26952 |
| Filter all | 58 | 20 | 6717 | 165.522 / 52.192 | 979 | 335 | 108 | 0.83640 | 0.27002 |

## Cross scroll (3 cubes)

| Policy | Offered | Approved | Added voxels | Raw / penalized | Splits | Merges | Merged IDs | Coverage | Precision |
|---|---|---|---|---|---|---|---|---|---|
| No bridges | 0 | 0 | 0 | 161.203 / 54.820 | 524 | 200 | 55 | 0.86567 | 0.27370 |
| Approve first ten | 30 | 30 | 6489 | 161.980 / 54.910 | 516 | 198 | 52 | 0.86643 | 0.27317 |
| Filter first ten | 30 | 5 | 1072 | 161.880 / 55.073 | 517 | 198 | 53 | 0.86577 | 0.27370 |
| Approve first k | 30 | 5 | 900 | 161.540 / 55.063 | 523 | 200 | 53 | 0.86573 | 0.27367 |
| Approve all | 45 | 45 | 10613 | 162.557 / 54.673 | 511 | 197 | 51 | 0.86710 | 0.27287 |
| Filter all | 45 | 8 | 2323 | 162.453 / 54.877 | 513 | 197 | 52 | 0.86627 | 0.27373 |

## Held out (2 cubes)

| Policy | Offered | Approved | Added voxels | Raw / penalized | Splits | Merges | Merged IDs | Coverage | Precision |
|---|---|---|---|---|---|---|---|---|---|
| No bridges | 0 | 0 | 0 | 44.150 / 7.810 | 1308 | 417 | 130 | 0.58590 | 0.15970 |
| Approve first ten | 20 | 20 | 2651 | 44.225 / 7.765 | 1306 | 418 | 128 | 0.58600 | 0.15960 |
| Filter first ten | 20 | 3 | 377 | 44.225 / 7.765 | 1305 | 417 | 130 | 0.58595 | 0.15975 |
| Approve first k | 20 | 3 | 238 | 44.150 / 7.810 | 1308 | 417 | 130 | 0.58590 | 0.15970 |
| Approve all | 146 | 146 | 33901 | 45.325 / 6.925 | 1288 | 418 | 109 | 0.58700 | 0.15795 |
| Filter all | 146 | 8 | 1470 | 44.490 / 7.765 | 1296 | 415 | 126 | 0.58610 | 0.15980 |

## Design and limitations

1. Start with all ten public ScrollGT 256³ cubes, five each from Scrolls 1 and 5. Six informed Guarded development. The split labels describe exposure of the reference mask model. The annotation data were public throughout.
2. For each cube, run `bridge_review.propose` once on its binary mask. Freeze the labels after thin-contact splitting and uninterrupted ridge unions. This is the no-bridge baseline. Keep only the Guarded candidates in their original order. Never rematch or rerank after a rejection.
3. Compare approving every one of the first ten candidates against filtering those **same** candidates. Two queues end at nine, giving 98 decisions. The exploratory full-queue comparison includes all 249 candidates.
4. For the simulated filter, draw a straight segment between each pair of tips. Use `review/evaluate.py` to sample that segment including its endpoints and the scoreable reference traces at intervals of at most one voxel. For each sample, query the nearest reference sample. Ties between different fibers within 1e-9 voxel count as unsupported. Require both endpoints and at least 90% of samples to match the same fiber within four voxels. This is a centerline test. It does not account for tube walls or transitive merges.
5. Apply each selection independently to the frozen labels with `bridge_review.apply_links`. Preserve the original priority order. Score the resulting labels with the pinned ScrollGT Python API, including all voxels from each accepted tube. The two-voxel scoring tolerance differs from the four-voxel review threshold. Report deltas between rounded per-cube scorecard values.

We added the matched-count control after inspecting initial Scroll 1 results. It uses the annotation-derived acceptance count per cube, so it also has privileged information. It controls the number of accepted candidates, leaving the identity of the approved links and the number of inferred voxels free to differ. Aggregates describe these ten cubes, which are clustered within two scrolls. A real review study would require independent, blinded decisions without reference overlays.

## Reproduce

Use the checkout and environment in [REPRODUCE.md](REPRODUCE.md). Set `GT` to the pinned ScrollGT checkout, then run these commands from the repository root with a fresh output directory. No CT or GPU is required. The simulation stores decision indices and metrics only.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python simulate_review.py "$GT" simulation-runs
python review_report.py simulation-runs --csv ../review-results.csv > ../review-summary.md
diff -u SIMULATION.md ../review-summary.md
diff -u simulation.csv ../review-results.csv
```
