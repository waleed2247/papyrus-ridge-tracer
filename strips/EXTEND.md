# Grow a 224 × 224 papyrus surface on CPU

Start with a checked 24 × 224 band. Grow another 200 rows in a 7.91 µm CT scan. Compare the four fits in cross-section before trusting either. The exporter produces dense TIFXYZ coordinates, flat CT samples and a local depth array for each fit. The simple height field requires one Y depth per (Z, X) coordinate. It cannot turn through an overhang.

[Matched Scroll 5 surfaces and XY cross-section](WIDE_FIGURE.md) · [Failure examples](PATCH_FIGURE.md) · [Measurements on Scroll 5](WIDE_RESULTS.md) · [Transfer to Scroll 3](TRANSFER.md)

## Try a public Scroll 5 patch

Use Python 3.12 and run from the repository root. The demo needs CPU, NumPy, SciPy and Pillow. It downloads about 181 MB once, verifies the inputs and computes four surfaces from the **same starting band without any fiber cues**. Use a new result path. Add `--offline` to reuse an already complete cache without network access.

```sh
python -m pip install -r requirements.txt Pillow==13.0.0
python strips/extend.py demo ../s5-patch --cache ../patch-data
python strips/check_demo.py ../s5-patch --cache ../patch-data
```

The final command checks the saved heights, absolute coordinates and sample values, then scores the predictions using the rest of the reference mesh. The expected output is

```text
narrow_regression  16045/37400 competitor hits, 12.195 voxels MAE
narrow_principal  4329/37400 competitor hits, 7.489 voxels MAE
wide_regression  11462/37400 competitor hits, 9.370 voxels MAE
wide_principal  738/37400 competitor hits, 4.509 voxels MAE
```

This is a deliberately illustrative case. On the same patch, following fiber offsets made the original CT tracker worse than continuing an initial tangent at those positions. See the [adverse case](PATCH_FIGURE.md). A low hit count alone can hide large misses. The results over [all eligible starts](PATCHES.md) matter more than this single output.

The inputs are PHerc. 172, scan 20241024131838 at 7.91 µm, cube `s5_07994_01994_05494_512`, public segment tag w052. The tile starts at full-scroll (Z, X) = (8250, 5750). Rows run toward increasing Z from 8250 through 8473, with the first 24 supplied. Check the [same +Z section](PATCH_FIGURE.md) at Z = 8362. The [wide comparison figure](WIDE_FIGURE.md) starts along the **other axis** of this patch.

- `band.npy` is the 24 × 224 supplied cube-local Y array in propagation order.
- `narrow_regression_ct_only.npy` and `wide_principal_ct_only.npy` and the two intermediate fits are float32 local Y predictions on a 224 × 224 ZX grid. The PNGs sample the original 8-bit CT at these depths. The sampling grid has no distortion correction. A striated image can still be on a wrong winding.
- Each `.tifxyz` directory has a `meta.json` sidecar, scale [1, 1] and three float32 TIFFs containing **absolute** X, Y and Z voxel coordinates. Do not add another origin. Each output receives a UUID based on its coordinate bytes. The script reads back the planes to check equality. Live import and editing in VC3D still need user testing.
- `run.json` records the frame, hashes, seed use, depth-boundary contacts and the [starting-band choice](CHOICE.md) in `preferred`. The demo selects `wide_principal_ct_only`. All outputs are unreviewed. Keep them separate from the original segmentation and credit the [source data and mesh contributors](../CT_DATA.md).

## Try your own patch

Use a C-contiguous 512³ ZYX NumPy array, uint8 or uint16. The latter is divided by 257 before tracking. Supply a floating-point .npy band in **cube-local Y voxels**, shape 24 × 224. For +Z the first dimension advances in Z and the second spans X. For +X the first advances in X and the second spans Z. The program checks heights, adjacent slopes, dimensions, spacing and bounds. It cannot verify that the starting depths belong to your intended physical sheet.

```sh
python strips/extend.py local ct.npy band.npy ../my-patch \
  --origin 7994 1994 5494 --tile 256 256 --axis z \
  --voxel-um 7.91 --confirm-aligned
```

Replace the full-scroll ZYX origin and cube-local tile start (Z, X) with your values. Advance toward increasing Z or X. Confirm alignment first. Optionally pass `--centers /path/to/centers.json` from a [registered local review queue](../review/PRIORITY.md#use-a-new-cube). This binds the CT file digest and origin. If supported paths cross the last seed row, the exporter also emits tangent and refined-offset fits under narrow regression and wide principal direction. No cues means no additional maps. A short queue can miss most crossings. The published patch trials used **all** eligible whole paths. Neither a filtered queue nor the [window detector](../review/LOCAL_WINDOWS.md) replicates that setting.

## A useful independent test

Pick a real contact case before viewing results. Record the scan, full-resolution frame, starting band, direction and the intended continuation on the far side. Keep the continuation private until predictions are fixed. Run the current local unwrapper and this tool from the same start. Inspect identical XY slices and include a failure if present. Report where the two surfaces first differ, which one follows the independently identified sheet, and whether any map needed a coordinate correction. Only share regions and data you have permission to release.
