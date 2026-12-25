# Synthetic sheet tracking results

The same target boundary starts every solve. Lower error is better. Cues that do not reach the supplied boundary or fall outside its gate still consume a queue slot. Every case contributes equally. See [design and limitations](SHEETS.md).

| Queue | Budget | Used / offered | Wrong vertices | Rows with sustained errors | Mean depth error (voxels) |
|---|---|---|---|---|---|
| No cues | 0 | — | 10.41% | 23.61% | 1.376 |
| Geometry | 3 | 168/216 | 7.68% | 17.45% | 1.063 |
| Mask model | 3 | 135/216 | 5.47% | 12.41% | 0.820 |
| Mask + CT | 3 | 184/216 | 7.00% | 15.97% | 0.977 |
| Shifted CT cues | 3 | 184/216 | 7.79% | 17.88% | 1.062 |
| Competing CT peak | 3 | 184/216 | 17.99% | 32.38% | 2.233 |
| Geometry | 6 | 330/432 | 6.98% | 15.89% | 0.981 |
| Mask model | 6 | 321/432 | 6.38% | 14.50% | 0.916 |
| Mask + CT | 6 | 339/432 | 6.44% | 14.67% | 0.923 |
| Shifted CT cues | 6 | 339/432 | 7.36% | 16.93% | 1.025 |
| Competing CT peak | 6 | 339/432 | 28.65% | 42.88% | 3.429 |

## Paired wrong-sheet error

Each difference is mask + CT minus the comparison in percentage points. Negative numbers favor the CT queue. Better, tied and worse count paired scenes. The range spans the six seed averages, each based on twelve related conditions.

| Budget | Compared with | Mean | Median | Better | Tied | Worse | Seed range |
|---|---|---|---|---|---|---|---|
| 3 | No cues | -3.41 | +0.00 | 15 | 53 | 4 | -11.07 to -0.15 |
| 3 | Geometry | -0.68 | +0.00 | 8 | 55 | 9 | -8.43 to +4.71 |
| 3 | Mask model | +1.53 | +0.00 | 4 | 58 | 10 | -3.85 to +6.81 |
| 3 | Shifted CT cues | -0.79 | +0.00 | 11 | 55 | 6 | -2.79 to +1.81 |
| 3 | Competing CT peak | -10.99 | -1.15 | 37 | 29 | 6 | -22.24 to -0.00 |
| 6 | No cues | -3.97 | +0.00 | 16 | 47 | 9 | -13.53 to +1.65 |
| 6 | Geometry | -0.55 | +0.00 | 10 | 53 | 9 | -9.27 to +6.49 |
| 6 | Mask model | +0.06 | +0.00 | 6 | 57 | 9 | -5.62 to +1.76 |
| 6 | Shifted CT cues | -0.92 | +0.00 | 12 | 54 | 6 | -2.40 to +1.74 |
| 6 | Competing CT peak | -22.21 | -17.60 | 45 | 19 | 8 | -39.73 to -5.72 |

## Wrong-sheet fraction by single factor

Groups vary one factor at a time and pool over the others. The three numbers 0, 12 and 18 describe central contrast changes. Percentages in the first column give the fraction of mask paths switching to the neighboring sheet and back.

| Factor | Cases | Budget | No cues | Geometry | Mask model | Mask + CT | Shifted CT cues | Competing CT peak |
|---|---|---|---|---|---|---|---|---|
| Parallel | 36 | 3 | 7.24% | 2.08% | 0.00% | 0.00% | 0.05% | 19.86% |
| Parallel | 36 | 6 | 7.24% | 0.50% | 0.00% | 0.23% | 0.05% | 35.07% |
| Pinched | 36 | 3 | 13.57% | 13.28% | 10.93% | 14.00% | 15.52% | 16.12% |
| Pinched | 36 | 6 | 13.57% | 13.46% | 12.76% | 12.64% | 14.67% | 22.22% |
| 0 | 24 | 3 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.30% |
| 0 | 24 | 6 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 4.32% |
| 12 | 24 | 3 | 0.00% | 2.36% | 0.00% | 4.07% | 2.81% | 9.17% |
| 12 | 24 | 6 | 0.00% | 4.48% | 4.73% | 4.97% | 3.08% | 27.00% |
| 18 | 24 | 3 | 31.22% | 20.68% | 16.40% | 16.94% | 20.54% | 44.50% |
| 18 | 24 | 6 | 31.22% | 16.47% | 14.41% | 14.35% | 18.99% | 54.62% |
| 25% | 36 | 3 | 10.41% | 6.03% | 5.41% | 4.84% | 6.38% | 20.26% |
| 25% | 36 | 6 | 10.41% | 4.81% | 4.06% | 4.24% | 6.16% | 32.60% |
| 50% | 36 | 3 | 10.41% | 9.33% | 5.53% | 9.16% | 9.19% | 15.72% |
| 50% | 36 | 6 | 10.41% | 9.16% | 8.70% | 8.64% | 8.56% | 24.70% |
