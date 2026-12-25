# Scroll 3 CT-only ablation

This post hoc comparison isolates two simultaneous changes in the [transfer study](TRANSFER.md). Every cell uses the same starting band, test geometry and CT data. No fiber guidance, new parameter fitting, coordinate shift or additional case selection enters the comparison.

**Pooling gradients over a wider neighborhood helped on Scroll 3 when the slope formula was held fixed.** With regression the pooled competitor-hit rate fell from 14.597% to 12.497%, with 128 tasks improving and 59 worsening. Mean absolute depth error fell from 12.554 to 11.637 voxels. The rate fell in five of the six cubes with eligible tasks. Excluding the two previously flagged cubes preserved the direction of the result.

Switching to the principal direction raised the pooled hit rate under both integration scales. This explains why changing both factors together obscured the benefit of wider pooling in the original comparison. Wide regression had the lowest pooled hit rate in this exploratory grid. These results suggest testing scale and slope separately on new regions before choosing either setting.

## Four fixed combinations

Narrow pools gradient products with a Gaussian of σ = 2.5. Wide uses three passes of a 19-voxel box filter in each dimension. Regression uses the local least-squares slope. Principal uses the orientation of the principal image gradient in the advance–depth plane. Both use Gaussian derivatives at σ = 1.2, the same regularizer and the same slope bounds. The two intermediate combinations were added after both diagonal results were known. We omit the two cubes with flagged normal-profile offsets only in the sensitivity analysis.

The primary measure is the pooled hit rate relative to competing local mesh components. Lower is better. Sustained errors count tracks with at least eight consecutive hits. Depth errors are in Y voxels, and near means within six voxels.

| Group | Tasks | Support | Slope | Hits | Hit rate | Sustained | MAE | Near | End MAE |
|---|---|---|---|---|---|---|---|---|---|
| All | 201 | narrow | regression | 1123416 | 14.597% | 46.21% | 12.554 | 40.88% | 21.540 |
| All | 201 | narrow | principal | 1265936 | 16.449% | 49.74% | 13.746 | 39.99% | 20.797 |
| All | 201 | wide | regression | 961839 | 12.497% | 40.07% | 11.637 | 44.03% | 20.746 |
| All | 201 | wide | principal | 1211582 | 15.742% | 45.13% | 14.404 | 42.90% | 22.227 |
| Without flagged | 191 | narrow | regression | 1033375 | 14.139% | 45.59% | 12.381 | 41.42% | 21.021 |
| Without flagged | 191 | narrow | principal | 1210251 | 16.559% | 49.98% | 13.761 | 40.35% | 20.905 |
| Without flagged | 191 | wide | regression | 890564 | 12.185% | 39.52% | 11.520 | 44.71% | 20.389 |
| Without flagged | 191 | wide | principal | 1150080 | 15.736% | 45.00% | 14.358 | 43.41% | 22.360 |

## Paired changes

Each row changes the indicated factor while holding the other fixed, except the last contrast which changes both. Differences are in percentage points. Negative values favor the change. Better, tied and worse count directional tasks.

| Group | Change | Pooled Δ | Median Δ | Better | Tied | Worse |
|---|---|---|---|---|---|---|
| All | Widen with regression | -2.099 | -0.862 | 128 | 14 | 59 |
| All | Widen with principal | -0.706 | -0.478 | 118 | 8 | 75 |
| All | Switch to principal, narrow | +1.852 | +0.714 | 85 | 1 | 115 |
| All | Switch to principal, wide | +3.245 | +0.065 | 79 | 18 | 104 |
| All | Both changes | +1.146 | +0.000 | 99 | 9 | 93 |
| Without flagged | Widen with regression | -1.954 | -0.862 | 122 | 13 | 56 |
| Without flagged | Widen with principal | -0.823 | -0.529 | 113 | 8 | 70 |
| Without flagged | Switch to principal, narrow | +2.420 | +0.920 | 79 | 1 | 111 |
| Without flagged | Switch to principal, wide | +3.551 | +0.187 | 73 | 17 | 101 |
| Without flagged | Both changes | +1.597 | +0.000 | 93 | 8 | 90 |

## Pooled competitor-hit rates within each cube

| Cube | Tasks | Narrow regression | Narrow principal | Wide regression | Wide principal |
|---|---|---|---|---|---|
| s3_00994_00494_01994_512 | 10 | 23.217% | 14.358% | 18.378% | 15.858% |
| s3_00994_01994_00494_512 | 0 | — | — | — | — |
| s3_00994_02494_01494_512 | 44 | 15.510% | 19.778% | 13.743% | 20.921% |
| s3_01994_01494_00994_512 | 6 | 12.712% | 15.664% | 13.958% | 16.669% |
| s3_01994_01994_01494_512 | 16 | 15.035% | 13.575% | 13.417% | 13.683% |
| s3_02994_02494_01994_512 | 58 | 9.935% | 11.213% | 6.459% | 8.712% |
| s3_03494_01494_00494_512 | 0 | — | — | — | — |
| s3_04494_00994_01494_512 | 67 | 17.355% | 20.729% | 16.432% | 19.960% |

## Verification and limits

The comparison checks the exact identifiers, site counts, hit counts, sustained errors, near counts, mean errors and end errors for narrow regression and wide principal against all 402 CT-only transfer records. This is a reproducibility check on public proxies. The [mesh coverage and identity limitations](TRANSFER.md) still apply. The same scan can contribute multiple related tasks, so counts cannot be treated as independent trials.

From the repository root with the same cache and local meshes as the [transfer run](TRANSFER.md), use a new output filename. The check reads the supplied transfer.csv.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python strips/transfer_ablation.py "$CT" "$MESH" rebuilt-grid.csv
python strips/transfer_ablation_report.py rebuilt-grid.csv > rebuilt-grid.md
cmp rebuilt-grid.csv strips/transfer_ablation.csv
cmp rebuilt-grid.md strips/TRANSFER_ABLATION.md
```
