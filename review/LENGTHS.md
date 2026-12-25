# How much fiber does a successful suggestion cover?

**Keep whole paths as the default when length matters.** At a cap of 50 per cube outside development, the native whole queue returned 227 strict hits in 735 suggestions, with 22,738 voxels of summed arc on the hits. The native window scan returned 335 hits with 18,255 voxels. Of the 294 whole suggestions at least 100 voxels long, 75 passed. No window suggestion reached 100 voxels. More short matches can coexist with less total length.

For a registered mask and CT, use [local_priority.py](PRIORITY.md#use-a-new-cube) for the whole-path queue. Use [local_windows.py](LOCAL_WINDOWS.md) to find shorter starting points. The recommendation concerns annotation agreement. We have no evidence here of how long a person spends reviewing a path, or how much papyrus can be unwrapped from it.

![Distributions of span and arc length by detector and budget, with counts and summed arc for strict hits on Scroll 5](lengths.svg)

## What was measured

Each **span** is the straight-line distance between a path's two endpoints. Its **arc** sums the lengths of all consecutive edges. Tables and plots use the proposed fractional coordinates evaluated against annotations. The data also include both lengths on the original integer paths, for comparison with the [window](WINDOWS.md) and [detector](../AXIS_WINDOWS.md) reports. All lengths are in voxels. Multiply by 7.91 for micrometers at the benchmark spacing.

A **strict hit** requires both endpoints and at least 90% of path samples to agree with one uniquely nearest annotation within two voxels. The wider measure uses four. Passing arc sums the entire arc of each strict hit. A pass permits some disagreement, suggestions can overlap, and several predicted IDs can match one reference fiber. This sum cannot establish unique traced length or physical continuity.

We evaluated the unchanged whole-path and short-window rankings with the native detector on all 21 cubes and the three-axis detector on all eight Scroll 5 cubes. The full-path 50-voxel floor is on integer span. Two whole candidates fell fractionally below it after refinement, one on Scroll 1 development and one in the three-axis Scroll 5 held-out set. Neither was a strict hit. The scan keeps the minimum after refinement as well.

## Scroll 5 results

At ten suggestions per cube the 256³ native scan raised hits from 4 to 7 of 20 and passing arc from 262 to 377. On 512³ it fell from 4 to 3 of 30 and from 324 to 162 voxels. The three-axis scan gave 7 of 20 and 3 of 30. The figure shows all four methods at both budgets.

The larger budget below is **up to 50 per cube**. Arc range gives the 10th and 90th percentiles. The 256³ held-out group has two cubes and the 512³ cross-scroll group has three.

| Group and method | Strict hits | Median span | Total span | Median arc | Arc range | Total arc | Passing arc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 256³ native whole | 7 / 85 | 66.8 | 6,396 | 70.5 | 54.2–108.0 | 6,695 | 466 |
| 256³ native scan | 15 / 85 | 51.7 | 4,445 | 53.2 | 51.3–58.1 | 4,599 | 810 |
| 256³ three-axis whole | 11 / 99 | 63.7 | 7,320 | 68.5 | 54.3–110.2 | 7,633 | 699 |
| 256³ three-axis scan | 21 / 99 | 52.0 | 5,183 | 53.5 | 51.5–57.3 | 5,350 | 1,124 |
| 512³ native whole | 13 / 150 | 101.5 | 25,103 | 106.4 | 58.7–490.2 | 25,994 | 1,720 |
| 512³ native scan | 27 / 150 | 52.7 | 7,967 | 54.0 | 51.4–57.1 | 8,146 | 1,458 |
| 512³ three-axis whole | 11 / 150 | 102.0 | 23,679 | 105.9 | 57.3–417.8 | 24,462 | 1,555 |
| 512³ three-axis scan | 24 / 150 | 53.1 | 8,001 | 54.3 | 51.3–57.5 | 8,178 | 1,303 |

At the same 41 + 44 suggestions on 256³, native and three-axis scans had nearly identical total arcs of 4,599 and 4,598. They produced 15 and 20 strict hits, with passing arcs of 810 and 1,073. This is the more informative detector comparison. At 512³ the native detector gave both more hits and more passing arc at the larger budget.

All 42 native scan hits in these two groups were shorter than 60 voxels. The native whole queue on 512³ had 5 strict hits among 84 paths of at least 100 voxels. On the eight Scroll 3 cubes, the latter count was 70 of 132. At the same 50 cap, the Scroll 3 native scan raised strict hits from 203 to 265 of 400, while passing arc fell from 20,233 to 14,478.

## How many hits can simple shortening explain?

Four controls use the same input cube, detector and refinement. We choose controls without opening skeletons. The first is the uncut parent of each selected window, regardless of its original rank. The other three match on **both integer span and integer arc**, each within 5% of the selected window. The assignment maximizes pair count, then minimizes summed relative error in the two lengths. Each alternate predicted ID can be used once. Refinement can change the differences slightly.

- **Same parent** selects a different range on the same original tree. Ranges can overlap. This tests whether the ranker chose a better location than another comparably short crop.
- **Original queue cropped** uses candidate ranges on the trees in the original whole queue. A match may use the exact selected range. At the 50 cap, 83 of 85 such matches on the held-out native group were identical. This is a weak control there.
- **Unused label** selects from labels absent from the scan queue. The held-out native queue exhausts the labels at the 50 cap, so no such pairs are available there.

The following table focuses on **parents that failed** the same strict test. A recovery is a scan pass whose own full parent failed. The last two columns restrict to failed parents with a distinct length-matched crop. This is a descriptive subset formed after scoring, with no re-selection on outcomes. Each comparison is at the 50 cap.

| Group and detector | Recoveries among all selected | Matched failed parents | Scan hits | Other crop hits |
|---|---:|---:|---:|---:|
| 256³ native | 9 / 85 | 50 | 8 | 6 |
| 256³ three-axis | 12 / 99 | 54 | 10 | 6 |
| 512³ native | 19 / 150 | 134 | 17 | 20 |
| 512³ three-axis | 18 / 150 | 132 | 16 | 20 |
| Scroll 3 native | 126 / 400 | 225 | 114 | 105 |

Many failed parents admit a short passing section even when the crop is chosen by length alone. On the larger Scroll 5 cubes that control did better than the selected crop. This limits what the increased hit count says about ranking quality. These are post hoc analyses of public cases, with dependent suggestions within each cube and no blind replication.

## Data and replay

- [Per-path lengths](../scores/lengths/length_paths.csv) contain each selection once up to the larger cap. Filter by rank for smaller budgets. A zero in the budget column denotes this shared ordered list. Reference IDs are zero-based within the cube and are set to −1 for wider-test failures.
- [Quantiles and totals](../scores/lengths/length_summary.csv) include means, minima, 10th, 25th, 50th, 75th, 90th percentiles and maxima for all paths and for strict hits. Percentiles use NumPy's linear interpolation, pooling paths within the named group. The equal budget is 41 and 44 on the two held-out Scroll 5 cubes.
- [Length bins](../scores/lengths/length_bins.csv) count hits and suggestions using left-closed, right-open intervals for each refined measure. [Paired controls](../scores/lengths/length_controls.csv) include unmatched capacity through the pair counts, discordant pairs, overlaps and length differences. Here `parent` is uncut, `same_parent` uses all matched alternate ranges and `failed_parent` is the subset in the table.

From the repository root use the [pinned setup](../REPRODUCE.md). Set `GT`, `CT` and `NML` to absolute paths for the ScrollGT checkout with data, [registered TIFF cache](../CT_DATA.md) and [verified full native exports](CENTERS.md). The three-axis step builds its own full exports, one cube at a time. Allow several GiB of RAM and at least 600 MiB of scratch space. Each evaluation checks the published outcomes available for that method, including the three 512³ window NML digests.

```sh
export PYTHONPATH="$GT/src" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
work=$(mktemp -d)
(cd review && python -B -m unittest test_lengths -q)
python review/length_prepare.py "$GT" "$work/three"
python review/length_evaluate.py "$GT" "$CT" "$NML" "$work/runs" native
python review/length_evaluate.py "$GT" "$CT" "$work/three" "$work/runs" three
python review/length_tables.py "$work/runs" "$work/tables"
python review/length_plot.py "$work/tables/length_paths.csv" "$work/lengths.svg"
diff -ru scores/lengths "$work/tables"
cmp review/lengths.svg "$work/lengths.svg"
```
