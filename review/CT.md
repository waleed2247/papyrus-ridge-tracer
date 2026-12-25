# Inspect one proposed path in a local CT crop

Use this after the [NML check](NML.md) and [geometry queue](GEOMETRY.md). Supply a real, authorized intensity crop of the **same full cube** as your prediction. No CT data is included. Keep generated pages private. They embed localized sections of the supplied volume.

## Run locally

From the review directory, use the existing cube, run and unedited NML. The NML may also be a shortlist with its original IDs. Set `VOLUME` to the exact full-scroll dataset name already recorded in that NML, `CT` to the matching local NumPy file and `SEED` to the tree ID you want to inspect. The origin in this example is specific to `s5_13497_01497_02497_256`. Independently verify the scan identity, axis directions, level, voxel grid, units and extent against the crop source before confirming alignment.

```sh
python inspect_ct.py "$cube" "$work/run" "$work/review.nml" "$CT" "$work/seed-$SEED.html" \
  --seed "$SEED" --volume "$VOLUME" --origin-zyx 13497 1497 2497 \
  --voxel-um 7.91 --source ct --confirm-aligned
```

Use a C-order numeric `.npy` in ZYX order with one finite intensity per voxel. No masks, labels, resampled images or surrounding context in the intensity input. NumPy files do not establish a scan identity or registration. The checks match the declared frame to metadata and NML, validate the entire prediction foreground and uncertainty against the original mask, then verify every selected edge box. A mislabeled, flipped or displaced intensity array can still pass those checks.

Open the generated HTML locally. Keep the template `ct_view.html` next to the Python script for generation. The finished page is self-contained and makes no network requests.

## Read the views

Move the slider through 17 equally spaced positions along the polyline including both ends. Each position rounds to the nearest voxel. The three orthogonal sections show a 65 × 65 voxel area centered on that location. The first view is intensity alone. The second marks the source label, other labels and unresolved voxels. Hatching lies outside the cube. Arrows identify increasing voxel axes. XYZ and the original intensity at the crosshair let you locate the same voxel in the source viewer.

The grayscale window is shared across all in-bounds sampled pixels, using the 1st and 99th percentiles with a min–max fallback. Clipping can hide subtle features. Inspect contacts, possible jumps and the areas between samples in the original scan. These pages cannot confirm that a seed follows one physical fiber.

## Synthetic regression checks

Run `python test_ct.py -v` to check geometry and rejection behavior without source data. For any artificial volume passed to the CLI, use `--source synthetic` so every position carries a prominent fixture warning. Testing used synthetic intensities only. No physical interpretation was tested.
