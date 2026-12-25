# Where would you inspect a growing patch?

**The patch that drifted had the highest local fiber coverage of all 28 trials.** On this set, growth distance was better at ranking whole patches for review. Within a patch, squares with little trace support tended to contain more benchmark disagreements than random squares at the same distance from the starting edge.

[Offline map viewer](viewer.html) · [Coverage of all 28 extensions](coverage.csv) · [Area on the predicted mesh](mesh_area.csv) · [Review experiment](REVIEW_TILES.md) · [Original CT slice](../../FIGURES.md)

Download the raw [viewer.html](viewer.html) file from GitHub and open it locally. It needs no server, scan downloads or benchmark answers. Choose **Traces** or **Raw field** to mark the least-supported 8 × 8 squares. Pick one square per eligible vertical band. Dashed boxes indicate equally ranked alternatives. Check missing geometry separately. The PNG button saves the underlying support map without boxes.

![Five squares selected from the fiber map of w059 L0, shown again at matching indices on the benchmark disagreement map. Two of the squares overlap the main cluster of flagged sites.](w059.png)

[Follow-up with OneSheet’s winding check](rescue/README.md) · An apparently perfect result on the 28 trials broke under small displacements. The grouped queue preserves all alerts.

## Two questions about the same patch

On the 1.9 mm w059 L0 example, 651 of 1,600 requested sites (40.7%) were close to a local fiber trace. Only 197 (12.3%) were close to a trace that also reached back into the approved starting strip. Weighting by predicted triangle area instead gives 40.1% and 11.5% of the available 3.43 mm². A local fiber can lie on an adjacent layer, so even dense support can accompany drift.

The [earlier experiment](../README.md) asked whether a path crossing the edge in a fixed frame could warn of separation. Only two paths met its criteria. Here the sampling frame follows the proposal itself. Shorter local chains qualify for coverage, and the starting-strip check asks only whether the same chain reaches back. Neither fraction certifies a continuous fiber on the intended sheet.

## Which patch should come first?

Of 28 PHerc. 139 trials, 20 failed the [public mesh benchmark](../../BENCHMARK.md). The nine shortest trials had one failure, the pictured case. All 19 longer trials failed. The following rankings use the entire requested grid and give ties equal weight. AUC is the fraction of failure–success pairs ranked in the right order, with half credit for ties.

| Review order | Failures in first seven, expected | AUC |
|---|---:|---:|
| Longest extension first | 7 | 0.975 |
| Lowest coverage by chains reaching the starting strip | 7 | 0.913 |
| [OneSheet](../../ONESHEET.md) refusal first, then lowest retention | 6 | 0.731 |
| Lowest raw field presence | 6 | 0.731 |
| Lowest local trace coverage | 5 | 0.606 |
| Most missing geometry | 6 | 0.600 |
| Uniform random order | 5 | 0.500 |

Chains reaching the starting strip cover a smaller fraction as growth distance increases. Of the seven patches that passed the OneSheet screen, reviewing the two with least local support would have missed both benchmark failures. This set cannot tell us how these rankings perform on a mix of successful and unsuccessful long extensions. See [case records](audit.csv) and [rankings by subset and radius](ranking.csv).

## Where should a reviewer look inside a patch?

For each eight-column band of growth, select one complete 8 × 8 window using only the proposal and the registered fiber field. Then count [wrong or uncovered benchmark sites](EVALUATION.md) at the selected grid indices. Ties are averaged over all minimum-support windows. The following percentages are the share of **reviewed** sites flagged, with the same review budget for every column of the table.

| Trials | Sites reviewed | Least trace support | Least raw presence | Random within band |
|---|---:|---:|---:|---:|
| All 28 | 30,272 | 55.07% | 50.51% | 45.21% |
| 24 distinct proposals | 27,072 | 56.20% | 51.69% | 46.20% |
| Excluding both w059 failures that passed OneSheet | 29,312 | 55.56% | 50.88% | 45.93% |
| Pictured w059 L0 alone | 320 | 29.06% | 38.44% | 10.63% |
| Other missed extension, w059 L1 at 3.8 mm | 640 | 45.70% | 39.81% | 29.58% |

On the pictured patch, inspecting one fifth of the grid selected 93 of 170 flagged sites. Raw presence did better here with 123 expected flags. Random selection averaged 34. Across all 28, the trace rule beat random in 21 trials, tied once and lost six times. It beat raw presence in 17. The [per-case results](review_tiles.csv) and [methods](REVIEW_TILES.md) include ties, width effects and exclusions. In particular, 52,160 sites in incomplete windows were excluded, 51,746 of them flagged. Those regions already warrant attention.

A related check compares valid sites in the same extension and growth column. Weighting each side by the smaller group size per column gives 42.71% flagged near a local trace versus 49.38% farther away. See [per-case comparisons](within.csv) and [pooled comparisons](groups.csv).

These are exploratory comparisons across 11 locations on one papyrus. The windows were designed after seeing errors. Adjacent sites are correlated, and the mesh scorer can use a triangle from another grid index. This measures where to inspect for geometric disagreements. It cannot identify the physical sheet, prove that a jump occurred or establish time saved. A useful next test is to fix the review rule on fresh proposals before seeing their corrections and record reviewer time and confirmed errors.

## How support is measured

1. Take the proposed XYZ surface, validity mask and the last eight approved columns. Build normals by finite differences. Only the known and requested masks come from the case file. The measurement reads no withheld XYZ, target normals or scores.
2. Use the [registered Lasagna-Fiber presence channel](FIELD.md). Transform each usable vertex at normal offsets of −16, 0 and +16 full scan voxels into the field grid. Interpolate the coordinates between those planes and at five subdivisions per 47.46 µm grid interval. Trilinearly sample the field and threshold at 127.5 in byte units. This threshold has no probability calibration.
3. Run the base [ridge tracker](../../../ridge/trace.py). Keep detector samples on chains whose endpoints span at least 24 nominal scan voxels (about 0.225 mm). The tracker can step across brief gaps. We add no samples for gaps and do no subsequent joining or smoothing.
4. Count a valid requested site once if a retained sample lies within six scan voxels (56.2 µm) both in the local grid including normal offset and in XYZ. For starting-strip coverage the same chain must have a sample at least 12 nominal voxels inside the strip and at most six normal voxels from it. A sample just behind the edge can support the first target column.
5. Divide by all requested sites, including missing predictions. [Coverage counts](coverage.csv) also include 3- and 9-voxel radii, valid-only local coverage and fractions dropping the first column. For [mesh area](mesh_area.csv), split target quads along the upper-left to lower-right diagonal, exclude triangles with invalid vertices and assign a third of each triangle's area to each vertex. This estimates support on available predicted geometry only.

The field is a model output from another scan. Registration error, missing data and unknown training exposure limit interpretation. The [field audit](FIELD.md) documents the zero-fill exposure found on w058 L0 at 320 cells.

## Reproduce

Run the [28-case CT replay](../../RUN.md) through the paired score check. Then enter this folder and follow the [field download and verification](FIELD.md) with the same environment. Use fresh output paths. The viewer and figure use Pillow. The figure also uses DejaVu Sans regular and bold.

```sh
python -m unittest discover -q
MAPS="$WORK/support"
python measure.py "$CASES" "$PRED" "$CACHE" "$MAPS"
python cards.py "$MAPS" "$WORK/cards"
cmp coverage.csv "$WORK/cards/coverage.csv"
python surface_area.py "$CASES" "$PRED" "$MAPS" "$WORK/mesh_area.csv"
cmp mesh_area.csv "$WORK/mesh_area.csv"
python viewer.py "$MAPS" "$WORK/viewer.html"
cmp viewer.html "$WORK/viewer.html"
```

For evaluation, build the [verified cell labels](EVALUATION.md) first. The optional second viewer adds a mesh-flag switch after computing the selections.

```sh
python compare.py "$MAPS" "$WORK/wrong" "$WORK/audit"
python summarize.py "$WORK/audit"
for f in audit.csv ranking.csv within.csv groups.csv
do
    cmp "$f" "$WORK/audit/$f"
done
python review_tiles.py "$MAPS" "$WORK/wrong" "$WORK/review_tiles.csv"
cmp review_tiles.csv "$WORK/review_tiles.csv"
python viewer.py "$MAPS" "$WORK/review.html" --labels "$WORK/wrong"
python illustrate.py "$MAPS" "$WORK/wrong" "$WORK/w059.png"
```

Credit the Vesuvius Challenge, G. Angelotti et al., Lasagna-Fiber and registration contributors, Mihajlo Nestorović for the benchmark, and the [OneSheet authors](../../ONESHEET.md). See [field sources](../FIBER_FIELD.md) and [benchmark attribution](../../BENCHMARK.md#attribution). Preserve [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) terms for derived maps, figures and data. Code uses the repository license.
