# PHerc0139 comparison on 13 of 80 cases

Each matched case has equal weight. They cover 8 winding locations.
Only the local prediction was scored here. The other results come from the upstream score tables.
A failure means more than 10% of the target area is uncovered or at least half a winding away.
Differences are local minus published. Cases at the same location reuse CT and geometry.

| Source | Score | Failures | Difference | Better / tied / worse | Failures avoided / introduced |
|---|---:|---:|---:|---:|---:|
| Local prediction | 65.6808 | 10 | — | — | — |
| Published GrowPatch | 84.5985 | 1 | -18.9177 | 1 / 0 / 12 | 0 / 9 |
| Published GrowPatch → SurfNet | 84.4608 | 1 | -18.7800 | 3 / 0 / 10 | 0 / 9 |
| Published SurfNet | 51.1938 | 11 | +14.4869 | 11 / 0 / 2 | 2 / 1 |
| Published Thin plate | 39.6138 | 13 | +26.0669 | 12 / 0 / 1 | 3 / 0 |
| Published Recto local | 71.1115 | 5 | -5.4308 | 5 / 0 / 8 | 1 / 6 |
| Published Recto local + fiber | 74.4200 | 4 | -8.7392 | 5 / 0 / 8 | 1 / 7 |

[Paired values](pairs.csv) · [Published scores](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/docs/results)

This subset cannot establish performance on the full benchmark.
