# Where a short extension goes wrong

![The same XY slice before and after annotation. The predicted line starts on the traced winding near the lower left, then bends above the reference as it advances right.](plate.png)

The gold line separates gradually from the teal reference. The same CT section without overlays appears at left. This is the local CPU tracker's output. We have no corresponding GrowPatch or SurfNet output mesh for this illustration.

**Selection after scoring.** Of nine 40-cell extensions, `0139_w059__04_extend_side_k40_s40__L0` had the lowest local score (70.82). Across its 1,600 target cells, 10.62% met the benchmark's wrong-sheet or missing-coverage rule. Within this patch, row 4 had the largest Euclidean separation of corresponding far-edge nodes. We took the level-one XY slice closest to the last approved point on that row. This illustrates a failure mode. A single section cannot establish physical winding identity or the frequency of such errors.

Both panels use level-one slice 2132, equivalent to level-zero Z = 4264.5. The crop starts at level-one X = 1216 and Y = 1122, with 116 × 116 samples at 18.724 µm. We clip intensities at the 1st and 99th percentiles, then enlarge both axes fivefold. We intersect the approved strip, reference and prediction with that same plane, using the evaluator's upper-left to lower-right triangle diagonal. White shows the last eight approved intervals and a dot at the boundary.

## What happens over 15.2 mm

![CT sampled along the five long reference patches and along the five predicted surfaces. Several fits lose the fine texture visible on the reference.](long_plate.png)

These are all five 320-cell extensions. The panels sample the CT separately at each reference and predicted XYZ position by trilinear interpolation on level two (37.448 µm). Each column shares a 1st–99th percentile display window. The 320 × 320 grid is displayed in surface coordinates, with 47.46 µm nominal cell spacing. Corresponding grid cells can end up far apart in the scan.

Navy marks samples missing from the image because the surface left the available CT crop or the tracker returned an invalid point. The percentages describe the fraction that could be rendered. All target sites still count for scoring, including those with no prediction.

## Replay

Run alongside `edge.py` with the inputs and output of the [benchmark](BENCHMARK.md). Set `CASES`, `CACHE`, `PRED` and `PAIRS` to the case folder, downloaded CT chunk directory, prediction folder and scored `pairs.csv`. Both scripts accept an optional `--pins` path to the chunk hash JSON. Use fresh output files and DejaVu Sans regular and bold.

```sh
python plate.py "$CASES" "$CACHE" "$PRED" "$PAIRS" /tmp/pherc139-section.png
python long_plate.py "$CASES" "$CACHE" "$PRED" /tmp/pherc139-long.png
```

The figures crop, reslice, contrast-window and annotate public data. Credit G. Angelotti et al., [*Vesuvius Challenge – CT Scans of Herculaneum Papyri*](https://scrollprize.org/data#how-to-cite), the Vesuvius Challenge mesh contributors and [Mihajlo Nestorović's benchmark](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). Figures are shared under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
