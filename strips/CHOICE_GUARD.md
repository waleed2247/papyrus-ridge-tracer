# When does the starting band pick a worse fit?

[All metrics, coverage and worst cases](CHOICE_GUARD_RESULTS.md) · [Every paired decision](choice_guard_paired.csv) · [Original choice](CHOICE.md)

The minimum-error pilot increased competitor hits on **54 of 298** extensions relative to narrow regression. Of these, 46 came from Scroll 3, including 24 on one cube (`s3_04494_00994_01494_512`). The other eight came from Scroll 5. Seventeen rises were at least five percentage points and nine were at least ten. All nine of the largest category came from Scroll 3.

Hits and absolute depth error tell different stories. On 31 of the 54 tasks both worsened. On the other 23 the surface was closer to the intended reference on average despite hitting a competitor more often. In the opposite direction, 19 extensions had fewer hits and higher MAE. The **largest rise in MAE** was 16.796 Y voxels on an extension whose hit rate *fell* by 6.292 percentage points. Moving far from every reference can evade the hit test.

## Requiring agreement across the seed row

An intuitive precaution is to switch away from narrow regression only when every quarter of the known row improves. This fallback cut the number of tasks with higher hit rates from 54 to 19. However, it also removed 95 of the 192 improvements, and it retained the worst hit increase of 39.359 percentage points. It kept 125 of 262 switches. Relative to the original pilot it worsened *all five* aggregate metrics on each scroll.

| Comparison across 298 extensions | Base | Band | Guard |
| --- | ---: | ---: | ---: |
| Competitor hits | 23.775% | 16.043% | 18.582% |
| Hits at 12–15 Y-voxel spacing | 36.788% | 25.108% | 29.435% |
| Hits over first 50 test rows | 5.630% | 3.002% | 3.991% |
| Mean absolute Y error | 12.997 | 10.076 | 11.135 |
| Tasks with both higher hits and higher MAE than base | 0 | 31 | 13 |

Simply switching less often also reduces opportunities for a loss. At the same number of switches, random retention would average 17.05 hit increases on Scroll 3 and 5.39 on Scroll 5. The guard had 15 and four. Its pooled hit rate was *higher* than random retention on Scroll 3 (14.074% vs 13.870%) and lower on Scroll 5 (27.676% vs 29.233%). At 12–15 Y-voxel spacing on Scroll 3 the fallback even exceeded base (21.660% vs 21.204%).

**Recommendation.** Keep the original band selector as the reviewed suggestion. Show both fits when they disagree. Four-block agreement alone cannot justify automatic acceptance. Inspect the first 50 rows before extending farther, especially where candidate fits diverge. The short-horizon figures measure the beginning of the existing fit. Repeated restarts with operator confirmation remain untested.

## Fixed comparison

This is a post hoc analysis on the same 298 directional patch extensions as [the band study](CHOICE.md). We knew its aggregate results, including 54 hit increases. We specified the four-block rule before measuring its outcomes and tested no other splits, thresholds or replacement rules. Nothing in this comparison is an independent holdout.

1. Start from a supplied 24 × 224 band. For each of four CT trackers, propagate from row 0 to row 23. Record absolute Y errors against that known row in transverse order. This uses the same local CT context as the original pilot. Only the first and last rows of the supplied geometry enter the pilot.
2. **Band** chooses the lowest mean over all 224 sites, with the existing tie order. **Base** always uses narrow regression. Divide the 224 sites into four consecutive blocks of 56, keeping their spatial order. For each block calculate the mean absolute error of base minus that of the band winner. Positive values favor switching.
3. **Guard** keeps the band winner only if all four differences are strictly positive. Otherwise use base. This checks whether the aggregate gain is spread across the start row. A block need only favor the winner over base. It need not rank it first. The blocks are correlated, so unanimity has no probabilistic confidence interpretation.
4. Restart from the supplied geometry and extend through rows 24–223. All three policies return a fit for every task. Switching coverage counts departures from base. There is no score credit for leaving out difficult tasks. As a control, retain a uniformly random subset of band switches of the same size within each scroll. The expected total of any additive loss is the base total plus the retained fraction times the original band change. The table reports the exact expectation.

For the replay we recompute all four pilot means using full CT fields and check agreement with the original cropped pilot at its seven stored decimal places. We independently recompute the base and band fits, checking every stored grid metric before scoring subsets. Guard always returns one of those fits. The policy functions receive CT fields and the seed band or the resulting residuals. Competitor locations, held-out depths, sheet labels, task coordinates and scroll identity never enter the switch.

## How to read the figures

[Eligibility and scoring](PATCHES.md) are unchanged. Hits pool sites where the nearest opposing reference is 10–36 voxels from target in Y. A prediction counts as a hit when within seven Y voxels of a competitor and at least two voxels closer to that competitor than to the intended surface. Sustained errors require eight consecutive hits per transverse track. Mean absolute error (MAE) and positions within six voxels (near) cover all 44,800 test sites per task. End MAE uses the last row.

The close-spacing subset uses **unrounded** nearest Y separation in [12, 15] at each assessable site. The hit test still considers *all* competing surfaces. This measures depth along Y. Distances normal to the sheet may differ. The short horizon uses the first 50 propagated rows (24–73) of the same fit. Neither diagnostic changes any decision. Percentage-point changes use each task's own assessable denominator. Both directions, neighboring surfaces and sites can reuse CT data. Counts do not represent independent trials.

S3 labels are local mesh components that may split a winding. S3 sensitivity excludes the [two previously flagged profile offsets](TRANSFER.md), one of which had no tasks. Six of eight S3 cubes and both S5 cubes yielded eligible tasks. The results concern this orientation, grid and reference coverage. They do not establish winding identity, text readability or a safe distance for propagation.

## Reproduce

Run the [original grid and choice checks](CHOICE.md) first. To regenerate the tables using the checked CSVs alone, run the following from the repository root.

```sh
work=$(mktemp -d)
python strips/choice_guard_report.py --paired "$work/choice_guard_paired.csv" > "$work/CHOICE_GUARD_RESULTS.md"
cmp strips/choice_guard_paired.csv "$work/choice_guard_paired.csv"
cmp strips/CHOICE_GUARD_RESULTS.md "$work/CHOICE_GUARD_RESULTS.md"
```

For a full replay set `CT` and `MESH` to the same two directories as in the original check. Only the two S5 and eight S3 CT and mesh files are required. No fiber masks are used.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python strips/test_choice_guard.py
python strips/choice_guard.py "$CT" "$MESH" "$work/choice_guard.csv"
cmp strips/choice_guard.csv "$work/choice_guard.csv"
```

[Block gains and subset counts](choice_guard.csv) store the four mean gains in transverse order. [Paired rows](choice_guard_paired.csv) include every policy's counts and errors. Columns ending in `_pp` and `_dm` are signed hit percentage-point and MAE changes from base. A positive number is worse. Columns ending in `_close` and `_first` count hits with denominators `close_n` and `first_n`.
