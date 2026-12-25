# Import a local Zarr region

Use [from_zarr.py](from_zarr.py) to crop an existing fiber segmentation, trace it, and export the predictions back to Zarr. An optional CT mode prepares an intensity crop for [path inspection](review/CT.md). The importer reads local directory stores, with a Zarr v2 array or an explicit level inside a group. It uses GDAL's multidimensional Zarr reader and NumPy. Python 3.11 or newer is required. The tested reader used GDAL 3.10.3 with system Python 3.13.5. The predictor can stay in its own Python 3.12 environment.

## From segmentation to labels

Run from the repository root. Set `GDAL_PY` to the Python executable with GDAL bindings. Use a trusted local store and a new output directory for every command. The example uses channel 0 of a T,C,Z,Y,X array with one timepoint. Omit `--channel` for a three-dimensional array.

```sh
GDAL_PY=/usr/bin/python3
"$GDAL_PY" -B -m unittest -v test_from_zarr
"$GDAL_PY" from_zarr.py fibers.zarr cropped-mask \
    --array predictions/0 --channel 0 --start 400 200 800 --side 256 --threshold 0.5
python trace_mask.py cropped-mask/mask.npz traced
```

The example assumes probabilities stored between zero and one. Set the threshold in stored units. For a 0–255 map, use the corresponding threshold in that range. Choose one mode.

- `--threshold T` sets foreground where stored values are greater than or equal to T.
- `--nonzero` merges all nonzero IDs in a nonnegative integer segmentation or binary volume. Original IDs do not survive. Use the intended fiber mask, excluding other semantic classes.
- `--ct` writes a finite C-order ZYX intensity cube to `ct.npy` for the inspector. It never predicts a mask from CT.

## Verify the frame

`--array` is the exact slash-separated path relative to the top-level store. Omit it only for a standalone array. Choose the desired level explicitly. `--start Z Y X` is a zero-based index **at that level** and defaults to 0 0 0. `--side` is the edge length, 1–512. The entire cube must fit. The importer reads eight Z planes at a time, applies no resampling, and writes ZYX regardless of storage order.

XYZ must occur once each. Optional T and C axes require `--time` or `--channel` whenever their length exceeds one. For missing axis metadata supply the storage order, e.g. `--axes xyz`, only after checking the original volume. An explicit order must agree with declared axes. OME-Zarr multiscales support named axes and scale, translation and identity transforms. Spatial scales must agree across axes in a common unit. Declared anisotropy, conflicting metadata and nonfinite samples stop conversion. If spatial scales are missing, verify isotropy yourself before tracing.

Each output includes `frame.json` with the selected path, order, size, offsets, channel/time indices, conversion rule and output file hash. A source `origin_zyx` supplies the voxel offset for the selected grid. A missing origin stays null. OME physical coordinates at the first extracted voxel, when available, are recorded separately from voxel indices. Record-level positions are not a registration between different scan volumes. Check the actual dataset identity, level, voxel spacing, axis directions and source origin before any overlay or export. The optional reader supports Zarr v2 directories with individual metadata files and defined fill values. Missing chunks use the store's fill. A partially downloaded store can look like empty material, so verify local completeness first. Unsupported codecs, corrupted inputs and chunks larger than 256 MiB may be rejected. There is no automatic level selection, remote fetch or Zarr v3 support.

## Reproduce a round trip

Set `GT` to the pinned ScrollGT checkout as in [REPRODUCE.md](REPRODUCE.md). Run the following from the repository root with unused output paths. The supplied offset and spacing apply to this cube only.

```sh
GDAL_PY=/usr/bin/python3
cube="$GT/data/fibers_s5_13497_01497_02497_256"
python trace_mask.py "$cube/mask.npz" ridge-example
python to_zarr.py ridge-example roundtrip.zarr --origin 13497 1497 2497 --voxel-um 7.91
"$GDAL_PY" from_zarr.py roundtrip.zarr reimport --array labels --side 256 --nonzero
python - "$cube" <<'PY'
from pathlib import Path
import json, sys
import numpy as np

cube = Path(sys.argv[1])
with np.load(cube/"mask.npz") as ref, np.load("reimport/mask.npz") as got:
    for key in ("shape", "packed"):
        np.testing.assert_array_equal(ref[key], got[key])
frame = json.loads(Path("reimport/frame.json").read_text())
meta = json.loads((cube/"meta.json").read_text())
for key in ("origin_zyx", "voxel_size_um"):
    if frame[key] != meta[key]:
        raise ValueError(key)
print("Foreground and frame agree")
PY
```

The check uses Ridge, which preserves the binary input. Repair can add foreground, so applying `--nonzero` to its exported labels includes the inferred voxels. The original Ridge exports passed this check for both `s5_13497_01497_02497_256` (1,137,386 positives) and `s3_00994_00494_01994_512` (9,559,591). Tests also exercise nested multiscale arrays, channel selection, transposed axes, a CT crop, invalid frame metadata and odd-sized packed masks. These checks cover file conversion and placement, not physical trace accuracy.
