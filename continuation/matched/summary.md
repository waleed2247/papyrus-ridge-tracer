# PHerc0139 comparison on 13 of 80 cases

Each matched case has equal weight. They cover 8 winding locations.
Only the local prediction was scored here. The other results come from the upstream score tables.
A failure means more than 10% of the target area is uncovered or at least half a winding away.
Differences are local minus published. Cases at the same location reuse CT and geometry.

| Source | Score | Failures | Difference | Better / tied / worse | Failures avoided / introduced |
|---|---:|---:|---:|---:|---:|
| Local prediction | 74.1946 | 5 | — | — | — |
| Published GrowPatch | 84.5985 | 1 | -10.4038 | 4 / 0 / 9 | 0 / 4 |
| Published GrowPatch → SurfNet | 84.4608 | 1 | -10.2662 | 4 / 0 / 9 | 0 / 4 |
| Published SurfNet | 51.1938 | 11 | +23.0008 | 11 / 0 / 2 | 6 / 0 |
| Published Thin plate | 39.6138 | 13 | +34.5808 | 13 / 0 / 0 | 8 / 0 |
| Published Recto local | 71.1115 | 5 | +3.0831 | 6 / 0 / 7 | 4 / 4 |
| Published Recto local + fiber | 74.4200 | 4 | -0.2254 | 6 / 0 / 7 | 4 / 5 |

[Paired values](pairs.csv) · [Published scores](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/docs/results)

This subset cannot establish performance on the full benchmark.
