# Reproduce the PHerc. 139 experiments

Follow the [pinned benchmark setup](BENCHMARK.md#rebuild-and-check-the-cases) through the two example checks. Keep the variables and run from this directory. The case builder and scorer require CPU PyTorch. The tracker only needs NumPy and SciPy. Keep the upstream checkout, scans, cases and predictions outside this repository.

## From one approved edge

The loader reads the case masks, immediately selects the approved XYZ positions and reshapes them into a strip. The solver receives only these coordinates and the CT crop. It has no fitted weights. It never reads the withheld XYZ positions, the target normals, the published scores or the comparison winding field. The public geometry was resampled upstream before masking. This is an open benchmark. The supplied case archives contain answers, so keep them away from a blinded reviewer.

1. Estimate a common frame from the approved edge. Advance every row at 47.46 µm per grid cell in its own plane. The planes share a forward and a normal direction. Transverse motion is constrained. The tracker can lose contact with a turning surface.
2. Project smoothed CT gradients into that frame. Pool their products at two scales. Estimate a slope either by regressing the normal displacement or from the principal direction. Limit angular changes, smooth across adjacent rows and gently relax offsets along the local normal.
3. Try all four fits across the last eight known columns. Choose the one with the smallest mean end-point error in XYZ, then restart from the approved edge. The common frame uses the whole approved band, including those eight columns. This is an internal choice heuristic.
4. Cover the entire square in a single run. Mark sites lost after leaving the interpolation domain as invalid. A masked region with zero intensity can still produce a valid-looking prediction. Score all target sites.

The primary run uses the public 9.362 µm scan of PHerc0139. The 40- and 80-cell cases use Zarr level one (18.724 µm CT pixels). The 160- and 320-cell cases use level two (37.448 µm). These choices limit memory and lose detail, especially at thin contacts. No fiber labels, segmentation fields or model predictions enter this tracker. It adapts the idea of the [small axis-aligned comparison](../strips/CHOICE.md) to oblique edges with different integration and smoothing. The two experiments cannot be pooled.

## Run all 28 cases

The cache contains 517 raw 128³ byte chunks, about 1.01 GiB, plus two metadata files. We verify SHA-256 for each. An absent chunk gets the specified Zarr fill only for a matching S3 NoSuchKey and an expected all-zero hash. Other errors stop the replay. Add `--offline` to the fetcher for a populated cache. The prediction writer requires fresh output files.

```sh
CACHE="$WORK/ct"
PRED="$WORK/pred"
PAIRS="$WORK/score/pairs.csv"
python fetch_edges.py "$CASES" "$CACHE"
python edge.py "$CASES" "$CACHE" "$PRED" --pins chunks.json
python score80.py "$UP" "$CASES" "$PRED" "$WORK/score" --require-extensions --chunk 200 --jobs 2
cmp pairs.csv "$PAIRS"
cmp summary.md "$WORK/score/summary.md"
```

[Render the CT views](FIGURES.md#replay) · [Compare a second unrolling](TURNS.md#reproduce) · [Screen the traces with OneSheet](ONESHEET.md#reproduce)

After downloading the second unrolling as in the turn comparison, compute the distance profile. The plot checks all five sets of bin totals against the saved turn table. To redraw without downloading anything, use only the last two commands.

```sh
python distance.py "$CASES" "$WORK/turns" "$PRED" "$WORK/distance.csv"
cmp distance.csv "$WORK/distance.csv"
python distance_plot.py > "$WORK/distance.svg"
cmp distance.svg "$WORK/distance.svg"
```

## Two sensitivity runs

For the 13 small cases only, cache another 647 chunks (about 1.26 GiB). The first run uses the raw voxel scale for the same numerical filters and two steps per cell. The second run holds nominal physical smoothing and three steps per cell equal to level one, scaling first derivatives by two. Both use a crop expanded backwards to cover the internal pilot. CT resampling, crop origin, interpolation and the spacing of the pooled gradient grid can still differ. We designed these follow-ups after seeing earlier results.

```sh
python fetch_edges.py "$CASES" "$CACHE" --native
python native.py "$CASES" "$CACHE" "$WORK/native"
python native.py "$CASES" "$CACHE" "$WORK/matched" --matched
for tag in native matched
do
    python score80.py "$UP" "$CASES" "$WORK/$tag" "$WORK/$tag-score" --chunk 200 --jobs 2
    cmp "$tag/pairs.csv" "$WORK/$tag-score/pairs.csv"
done
```

## Exchange one prediction

[Export the approved-only input](BENCHMARK.md#hand-one-case-to-a-reviewer) before exposing any prediction. Ask the reviewer to preserve the original grid, approved coordinates, scale and scan frame. Have them record their tool, version, settings, any manual edits and where they elected to stop. Missing cells must be XYZ triples of −1. A native tool that changes grid layout needs its own resampling step before import. Keep that procedure with the result.

This round trip converts our prediction for inspection, then scores the TIFXYZ file as if it had come from another operator. The real reviewer would supply their own surface folder in the second command. For a blinded comparison, keep the local prediction and score table hidden until their result is saved.

```sh
NAME=0139_w059__04_extend_side_k40_s40__L0
python exchange.py to-tif "$UP" "$CASES" "$NAME" "$PRED" "$WORK/fit.tifxyz"
python exchange.py from-tif "$UP" "$CASES" "$NAME" "$WORK/fit.tifxyz" "$WORK/returned"
python score80.py "$UP" "$CASES" "$WORK/returned" "$WORK/returned-scores" --chunk 200
```

All 28 local predictions survived this round trip with identical coordinates and masks. This checks file interchange. Independent operator results are still needed.
