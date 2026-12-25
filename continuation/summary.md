# PHerc0139 comparison on all 28 extension cases

Each matched case has equal weight. They cover 11 winding locations.
Only the local prediction was scored here. The other results come from the upstream score tables.
A failure means more than 10% of the target area is uncovered or at least half a winding away.
Differences are local minus published. Cases at the same location reuse CT and geometry.

| Source | Score | Failures | Difference | Better / tied / worse | Failures avoided / introduced |
|---|---:|---:|---:|---:|---:|
| Local prediction | 55.8018 | 20 | — | — | — |
| Published GrowPatch | 81.8161 | 7 | -26.0143 | 4 / 0 / 24 | 0 / 13 |
| Published GrowPatch → SurfNet | 82.7039 | 6 | -26.9021 | 4 / 0 / 24 | 0 / 14 |
| Published SurfNet | 33.7332 | 26 | +22.0686 | 26 / 0 / 2 | 6 / 0 |
| Published Thin plate | 24.3929 | 28 | +31.4089 | 28 / 0 / 0 | 8 / 0 |
| Published Recto local | 71.3029 | 16 | -15.5011 | 6 / 0 / 22 | 4 / 8 |
| Published Recto local + fiber | 70.9971 | 16 | -15.1954 | 6 / 0 / 22 | 4 / 8 |

[Paired values](pairs.csv) · [Published scores](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/docs/results)

This subset cannot establish performance on the full benchmark.
