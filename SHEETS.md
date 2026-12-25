# Can a fiber queue keep a small surface on one sheet?

We fit a 2D mesh to two nearby, simulated sheets and measured how often it moved onto the wrong one. Only the target's starting edge was supplied. With six suggestions, **6.44%** of vertices were nearer the wrong sheet using CT-ranked paths. The corresponding rates were **10.41%** without paths, **6.98%** using geometry and **6.38%** using mask features alone.

The effect depended on image contrast. When the neighboring layer was strongly favored in the middle of the image, adding CT-ranked paths reduced wrong-sheet vertices from 31.22% to 14.35%. At the middle contrast setting, the same policy raised error from zero to 4.97%. Against geometry it helped in ten scenes, tied in 53 and hurt in nine. The median difference was zero. The mask-only ranker had the lowest mean error at both budgets.

**This is a synthetic stress test.** Its 72 scenes come from just six random seeds. It does not establish real-scroll unwrapping gains or show a consistent advantage for CT ranking. Treat the suggested paths as hypotheses. Inspect them before using them as constraints.

[All controls and strata](SHEET_RESULTS.md) · [Per-case counts](sheets.csv) · [Generator and solver](sheet_test.py)

![Simulated scan sections and wrong-sheet maps, including a case where CT cues move 44 percent of mesh vertices to the neighboring layer.](sheets.png)

The figure fixes the first seed and the larger switch rate and queue budget. It shows all three contrasts and both shapes. The maps are schematic, with different horizontal and vertical sampling. In the fourth row both learned queues introduce an error. In the fifth row all three queues correct the jump. In the last row none prevents it.

## Controls and exposure

A single pilot (seed 123, pinched, contrast change 16, half of paths switching) exercised the full pipeline. It was excluded before running the following grid. We fixed all parameters and retained every combination. This is an exploratory local experiment with public ranker weights, without independent preregistration.

- Six seeds, 6101 through 6106. Each reuses the same random phases, sheet ordering, texture, noise and strand ordering across twelve conditions.
- Parallel or pinched geometry, three central contrast changes (0, 12 or 18 intensity units per sheet) and two rates of false joins (25% or 50%). The mask changes with the switch rate while the intensity image stays fixed.
- Budgets of three and six distinct predicted labels. Apply the original geometry queue, frozen mask-only ranker or frozen mask-plus-CT ranker. The model weights, fitted on real cubes, are unchanged. No fractional refinement is used.
- The two placement controls reuse the exact CT selections and starting-boundary gate. The shifted control moves each path eight rows cyclically and translates its depth to preserve its displacement from the given starting boundary. Surface shape can remain correlated across those rows. The adversarial control moves each depth cue to the brightest intensity sample at least five voxels from the path. This can target an unrelated ridge and is intentionally harmful. Neither control consults the true sheet assignments.

Including the unassisted solve, this gives eleven fits per scene and 792 fits in total. Within a scene the CT data and starting boundary are identical across policies. Queue sizes are equal, although the number of usable constraints can differ. The unassisted result is shared by both budgets. Repeated conditions, vertices and rows are dependent.

## Scene generator

Each 144³ cube has two smooth, sinusoidally curved height fields. The generator randomizes which sheet is above. Their Z separation is either 12 voxels everywhere or about five at two curved pinch lines and about 12 away from those lines. These are folds without overhangs. The 8-bit image combines two Gaussian ridges of width σ = 1.55 voxels, identical longitudinal strips on both layers, separate correlated texture and independent voxel noise. Base peak amplitudes are 90 on the target and 68 on the neighbor. In the central band the generator subtracts the contrast change from the target and adds it to the neighbor.

The paired binary mask models a segmentation with real continuations and spurious connections. Of 16 longitudinal strands, 12 start on the target and four on the neighbor. In each group a fixed fraction transitions to the other layer in the central band and returns. The remainder stay on one layer. Random offsets and varying radii affect both groups. The generator constructs the masks directly. The nominal 7.91 µm spacing is for the NML frame only.

## From a mask to a mesh

1. Run the shipped Ridge v2.1 predictor on the mask. Export and recheck the actual NML paths with the ScrollGT parser. Apply the published queues to the same candidates, each spanning at least 50 voxels. The frozen models use [local profile measurements](review/PRIORITY.md). This 144³ input size is outside the two sizes in the real-cube comparison.
2. The surface has 16 rows at Y = 8, 16, …, 128 and 65 columns at X = 8, 10, …, 136. Each vertex chooses an integer Z from 48 through 96. The only supplied target coordinates are the rounded starting depths at X = 8. The far boundary is free.
3. Require an increasing-X path reaching X = 8, with interpolated starting depth within four voxels of the supplied boundary at the closest mesh row to its mean Y. A rejection consumes its slot. Interpolate accepted paths only over their covered columns. No oracle repairs or retries are available.
4. At each vertex and candidate depth use the mean intensity over Y−1, Y and Y+1. Each accepted cue adds a Gaussian reward of peak 45 and σ = 2 voxels in depth. Round the combined reward to integer units. All queues get the same cue strength.
5. Maximize total reward minus 15 times the sum of absolute depth changes along X and four times the sum along Y. These are per-edge penalties on the sampled mesh. An ordered-label minimum cut solves this discrete objective jointly across all rows. One binary threshold per depth step encodes each height. Monotonicity arcs enforce valid heights, adjacent thresholds on neighboring vertices penalize height differences, and source or sink arcs encode reward differences. The starting-depth bonus exceeds the maximum benefit of violating that boundary. The code checks the cut value against the direct mesh energy and tests 30 tiny random problems against exhaustive enumeration.

The primary measure is the fraction of mesh vertices **strictly closer in Z to the neighboring surface** than the target at the same XY coordinate. It includes the anchored column. Sustained errors count rows with five or more consecutive wrong vertices spanning at least eight voxels. Absolute error is the mean absolute Z deviation from the target, in voxels. Neither surface identity enters the graph cut. Ground truth is used for simulation, the starting boundary and subsequent evaluation.

This is a local surface extraction test. It omits multi-winding topology, crossings, realistic scanner artifacts, full flattening and any reading task. A misplaced high-confidence path can pull a whole patch onto the wrong layer.

## Reproduce

From the repository root, use the [pinned environment and ScrollGT checkout](REPRODUCE.md). The benchmark generates its own arrays. It needs no CT download or GPU. Use a fresh directory for the runs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
python sheet_test.py synthetic-runs --workers 2
python sheet_report.py synthetic-runs --csv rebuilt.csv > rebuilt.md
cmp rebuilt.csv sheets.csv
cmp rebuilt.md SHEET_RESULTS.md
```

Optional illustration with Pillow and DejaVu Sans regular and bold, tested with Pillow 13.0.0. It reruns the six displayed scenes and checks their queue orders and mesh metrics against the saved records.

```sh
python sheet_figure.py synthetic-runs rebuilt.png
```
