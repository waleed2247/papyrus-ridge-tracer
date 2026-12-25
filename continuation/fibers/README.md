# Can fibers flag the gradual drift on w059?

**No reliable warning in the pictured region.** The [original 1.9 mm run](../FIGURES.md) was CT-only. In this follow-up we traced a public fiber prediction from a second scan of the same papyrus. Two candidate paths passed the main edge check. Neither reached the XY section in the image. One flagged a disagreement elsewhere, at exactly the same step on both the prediction and the reference.

![CT-only extension on PHerc. 139. The gold line gradually separates from the reference in teal. No fiber is drawn.](../plate.png)

The section is at Z = 4264.5. The values below refer to the advancing portion of each accepted path, in level-zero scan voxels. A step measures forward distance along the local frame. A warning gives the end of the first qualifying eight-step run.

| Path | Z range | Steps on proposal | Warning on proposal | Warning on reference |
|---|---|---:|---:|---:|
| 201 | 4304.46–4312.18 | 199 | None | 169 |
| 231 | 4429.04–4435.37 | 198 | 120 | 120 |

A disagreement tells us that a reconstructed path and a surface separate. Either could be wrong. The absence of a path at the location of interest gives us **no evidence of safety**.

[Follow-up on all 28 extensions](coverage/README.md) · The pictured failure had the highest local fiber coverage. Selecting small, poorly supported squares within each patch was more useful than ranking whole patches by coverage.

## How much support was there?

| Fiber grid origin | Link chain ends | Candidate paths | Cross nominal edge | Eligible |
|---|---|---:|---:|---:|
| Metadata scale | Yes | 384 | 42 | 2 |
| Metadata scale | No | 618 | 5 | 0 |
| Block center | Yes | 380 | 43 | 3 |
| Block center | No | 612 | 4 | 0 |

Linking can bridge gaps. With linking disabled, no single chain qualified, so the result depends on inferred continuity. Shifting the sampling convention produced a proposal warning on another path with no corresponding reference warning. That path stayed at Z ≥ 4430, far from the displayed slice. A separate check using only the inner 11 anchor samples kept the same two main paths but moved the proposal warning from step 120 to 34, and its reference warning to 119. Warning timing is sensitive to small changes in anchoring.

[Path counts](support.csv) · [All warnings and positions](warnings.csv) · [Inner anchor counts](seed-only/support.csv) · [Inner anchor warnings](seed-only/warnings.csv)

## Procedure

- **Input.** The case is `0139_w059__04_extend_side_k40_s40__L0`. Use the original dense prediction. Register the [published Lasagna-Fiber presence field](FIBER_FIELD.md) from scan 20260102150214 to the benchmark frame. The field spacing is 19.192 µm. It is a model output whose training exposure here is unknown.
- **Sampling.** Define forward U, transverse V and normal W using the same approved strip as the CT tracker. Put the origin at the mean of its terminal edge. Resample the field at 9.362 µm steps in a 256 × 192 × 320 V,W,U grid. Interpolate the registration on an eight-step lattice and check its error on 2,048 samples. Threshold the trilinearly interpolated byte values at 127.5. This fixed threshold is exploratory. Resampling adds no new resolution.
- **Tracks.** Use the repository's [chain finder, optional link step and smoothing](../../ridge/trace.py). Require a monotone segment covering at least 12 forward voxels on either side of U = 0. Interpolate at integer U. Only one crossing per path is counted. Stop at the first position outside the proposal's projected support.
- **Anchor.** Interpolate surface height using linear interpolation of projected vertices in U,V. This is a local diagnostic with a different geometry from the benchmark scorer. Keep a path only if it stays within six normal voxels of the surface at all 13 positions U = −12 through 0. The actual terminal edge varies from about −1.01 to +0.62. The nominal anchor can therefore straddle the edge. The second version uses only the approved strip and U = −12 through −2.
- **Warning.** Subtract the median signed offset in the anchor. Flag eight successive forward samples where the remaining path-to-surface offset is at least six voxels in the same direction. Only after selecting paths and freezing proposal warnings, apply the same offsets to the reference. A missing value breaks a run. This control uses identical paths and proposal-defined support. The complete paths can depend on future samples, so this is a retrospective check.
- **Tables.** Zero in a warning column means no warning. Length is the forward sample count. Across is transverse position at U = 0. Anchor is the baseline signed offset. The reference site count covers finite comparisons. Max gap is the largest absolute proposal-to-reference height difference along those sites. Path IDs are local to one run. The offset column uses fine-scan voxels.

This test was designed after inspecting a failure. It neither estimates a general detection rate nor identifies individual physical fibers. No correction or production decision was made from these warnings.

## Reproduce

Use the [benchmark setup](../BENCHMARK.md) and [CT predictions](../RUN.md) for the cases and prediction directories. Then run the [fiber field setup](FIBER_FIELD.md) from this folder. Keep the same environment variables and use fresh output directories.

```sh
python test_probe.py
python probe.py "$CASES" "$PRED" "$WORK/probe"
python probe.py "$CASES" "$PRED" "$WORK/probe-inner" --seed-only
for file in support.csv warnings.csv
do
    cmp "$file" "$WORK/probe/$file"
    cmp "seed-only/$file" "$WORK/probe-inner/$file"
done
```

Only w059 L0 is consumed. Source links, registration checks and attribution are in [the field notes](FIBER_FIELD.md).
