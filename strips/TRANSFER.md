# Transferring the patch test to Scroll 3

The two [Scroll 5 patch estimators](PATCHES.md) were applied unchanged to all eight public Scroll 3 cubes. We kept Y as the depth axis, including where a different direction might better describe a local sheet. Two cubes had no eligible tasks and remain in the exclusion table. The six others supplied 201 directional tasks, or 1,608 fits across both estimators and all four guidance methods.

**The wide principal-direction CT estimator did not reduce the pooled competitor-hit rate on Scroll 3.** With CT alone, the original and wide estimators gave 14.597% and 15.742%. With Ridge guidance those rates were 14.441% and 15.795%. The wide estimator had higher rates across all four guidance methods. This conclusion concerns the primary measure. With CT alone the wide estimator placed more sites within six voxels of the target (42.90% versus 40.88%), even as mean absolute depth error increased from 12.55 to 14.40 voxels.

The effect of fiber guidance was small and mixed. With the original tracker, Ridge reduced the pooled hit rate by 0.156 percentage points against CT alone. It helped on 67 tasks, tied on 77 and hurt on 57. With the wide tracker the rate increased by 0.052 points. Fifty-three tasks had no compatible path. The median change against CT alone was zero with both estimators. Excluding the two previously flagged cubes retained the same direction for each comparison.

[All measured outcomes](TRANSFER_RESULTS.md) · [Eligibility and exclusions](transfer_cubes.csv) · [Per-task scores](transfer.csv) · [Driver](transfer_patches.py) · [Paired checks](transfer_summary.py)

The [four-way analysis](TRANSFER_ABLATION.md) separates these changes. Widening the neighborhood while keeping regression improved the result. The [starting-band rule](CHOICE.md) uses this comparison to select among all four fits locally.

## What transferred

The transfer calls the same `patch_study.run` function twice per cube. It changes only the estimator flag. The original tracker uses a local least-squares slope. The wide tracker takes the principal gradient direction in each advancing plane, pooling derivative products with three 19-voxel box passes. We retained the same slope bound, propagation rule, cue weights and controls. Neither method was tuned on Scroll 3 for this exercise.

The same four 224 × 224 ZX tiles, two directions and component screen apply. The first 24 rows are supplied. The next 200 are predicted. Each guidance mode sees the same image and starting band. Ridge uses every qualifying refined path that touches the starting band. The tangent and reflection controls retain the same projected path locations, lengths and starting checks. The full mesh defines task eligibility and scoring. The forward update receives no future mesh depths.

The primary comparison is the pooled competitor-hit rate. A test site is assessable when the nearest other component is 10–36 Y voxels from the target. A hit means that some other component lies within seven voxels of the prediction and is at least two closer than the target. Mean absolute depth error and the fraction within six voxels use every test position. These additional measures matter because drifting well away from all known components can also lower the hit rate. See [the base protocol](PATCHES.md) for all thresholds.

## Why the interpretation is different

The Scroll 3 references are cropped from the public 7.91 µm Thaumato OBJ. [The mesh extractor](scroll3.py) retains local triangles after edge-length and area checks. It assigns IDs by shared-vertex connectivity within the crop. Cropping can disconnect pieces of one physical sheet. Distinct windings can also remain connected elsewhere in the crop. The stored `winding` field therefore names a **local mesh component**. A competitor hit is evidence of disagreement with a local surface proxy. It does not prove a physical sheet jump.

Two cubes had previously raised alignment concerns. The mean intensity along the supplied normal peaked at **−16 voxels** in `s3_00994_00494_01994_512` and **+13 voxels** in `s3_03494_01494_00494_512`. For each cube we average the trilinearly interpolated CT intensity over triangle centers at integer normal offsets −24 through +24, using centers with all coordinates strictly between 25 and 486. This diagnostic is sensitive to contrast, the sign of the supplied normal and nearby structures. A peak away from zero may reflect another layer. Neither a peak nor its direction proves a registration error.

The primary comparison retains all eligible tasks, with no coordinate shifts. A sensitivity comparison omits the two flagged cubes together. Only the first contains eligible tasks, so that comparison removes ten. None of the 191 remaining tasks was selected by score. Cubes, mesh components, nearby positions and traversals share data. The test does not establish transfer to independent scrolls or yield independent observations at every vertex.

## Reproduce

Use the [pinned setup](../REPRODUCE.md), corresponding [CT cache](../CT_DATA.md), verified full NML exports and Scroll 3 mesh directory. The mesh directory must contain the eight cube-named NPZs produced by `strips/scroll3.py`. Their triangle, component and origin digests are checked against [the strip input records](inputs.csv). Start from the repository root with a fresh result directory.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
python strips/transfer_patches.py "$GT" "$CT" "$MESH" transfer-runs --nml-dir "$NML" --jobs 2
python strips/transfer_summary.py transfer-runs --csv rebuilt.csv --cubes cubes.csv > rebuilt.md
cmp rebuilt.csv strips/transfer.csv
cmp cubes.csv strips/transfer_cubes.csv
cmp rebuilt.md strips/TRANSFER_RESULTS.md
```

Omit `--nml-dir "$NML"` to regenerate the complete masks' Ridge paths with the pinned predictor. One worker is the default. No patch images or coordinate fields are saved. The report checks the eight source digests, all attempted and eligible counts, identical task and accepted-seed lists, support sizes, assessment denominators, and the no-cue equality condition on both estimators.
