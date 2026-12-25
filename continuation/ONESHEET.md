# Can low OneSheet retention flag failed extensions?

[Every trace and the full cross-tabulation](ONESHEET_RESULTS.md) · [Exact counts](onesheet.csv) · [Original benchmark](BENCHMARK.md)

On the 28 PHerc0139 extensions, the cutter retained under 80% of eligible quads on **16 of the 20 failed traces**. It refused two more failures because too few positions passed the normals and field check. Routing both outcomes to review catches 18 failures, but also sends three of eight benchmark successes for review. Of the seven traces that passed, two failed the benchmark.

| Original outcome | Under 80% | Refused | At least 80% |
| --- | ---: | ---: | ---: |
| Failure | 16 | 2 | 2 |
| Success | 3 | 0 | 5 |

**Do not use high retention as clearance.** Both misses on w059 kept 100% of their eligible quads despite 10.62% and 29.58% benchmark wrong area. Conversely, two 40-cell extensions on w056 at location 0 both scored 90.27. Retention was 47.20% with a 64-cell starting band and 100% with 40 cells. The length of the supplied band affects the measurement.

The cases are strongly confounded by length. As a post hoc comparison, reviewing every extension longer than 40 cells would catch 19 of 20 failures with no false alerts here. No longer case succeeded, so this set cannot show whether the cutter distinguishes good long extensions from bad ones. The result says little about OneSheet’s intended downstream spiral fit.

## What we tested

This is an exploratory transfer test after inspecting the benchmark results. [OneSheet v0.19.0](https://github.com/praysimanjuntak/onesheet/releases/tag/v0.19.0) cuts questionable seams so that separate pieces can be used in a spiral fit. Its retained fraction is a trace health measure. We used 80% as a fixed screening threshold from community discussion. The packaged README does not establish a calibrated failure threshold for these extensions.

We passed each of the 28 predicted meshes as one trace, including its approved starting strip. The cutter sees only the predicted XYZ coordinates and validity, the scan ID and its own public Lasagna fields. The pre-cut benchmark labels are attached after the decision. We did not fit the resulting pieces or measure their effect on a downstream solver.

The model grid has a nominal pitch of 47.46 µm, so we took rows and columns 0, 4, 8, … of the full grid. This yields a nominal spacing of 20.28 voxels in scan 20250728140407 at 9.362 µm per voxel, inside the tool's 18–22 range. Invalid vertices are marked −1. The kit applies its own registration, normal check, density lookup, erosion, component selection, cuts and minimum piece size. The denominator counts eligible quadrilaterals in its eroded footprint. The numerator counts quads with all four vertices in one retained piece. We use the exact counts, before the command line rounds percentages. Traces refused by the tool have no retention value.

Coverage is crucial. Missing positions can increase benchmark error yet never enter the retention denominator. Conversely, a cut through the approved strip can lower health without indicating a failed extension. The original [benchmark](BENCHMARK.md) flags more than 10% uncovered or wrong-sheet target area. Trials share locations and some target geometries. This test cannot certify any individual trace or establish a general detection rate.

## Reproduce

Run in the directory of these scripts using the [benchmark environment](BENCHMARK.md). Set `PRED` to the 28 NPZ files' directory and `WORK` to a fresh working directory. The script verifies the release ZIP hash before importing its Python modules. It writes each trace as temporary tifxyz, uses the kit's own PHerc0139 functions and writes its pieces in temporary storage. The kit downloads Lasagna samples from the public data bucket and caches sampled values under the working directory. The CSV records a hash of transformed coordinates, normals and densities for each trace. A fresh cache rechecks the live data.

```sh
python -m pip install numcodecs==0.18.0 requests==2.34.2
curl -fL https://github.com/praysimanjuntak/onesheet/releases/download/v0.19.0/onesheet-clean.zip -o "$WORK/onesheet-clean.zip"
python onesheet_check.py "$WORK/onesheet-clean.zip" "$PRED" "$WORK/lasagna" "$WORK/onesheet.csv"
cmp onesheet.csv "$WORK/onesheet.csv"
python onesheet_report.py "$WORK/onesheet.csv" > "$WORK/ONESHEET_RESULTS.md"
cmp ONESHEET_RESULTS.md "$WORK/ONESHEET_RESULTS.md"
```

The default failure labels come from the local [paired scores](pairs.csv). Use `--pairs` for a regenerated score table. The summary alone can be reproduced with `python onesheet_report.py`.

Credit to Pray Apostel for OneSheet, the Lasagna contributors and the Vesuvius Challenge for the public fields. OneSheet's code is MIT licensed. Its derived dataset, images and weights are CC BY-NC 4.0. No external code, scanner fields or output meshes are bundled here.

For this run we cached the 4,536 requested public channel chunks before replay through the kit's reader. It treated missing HTTP 404 chunks as absent predictions. We verified a byte-identical second CSV from the kit's sample cache and checked the command-line piece counts, rounded percentages and refusals on all 28 traces.
