# Short fiber windows from your own mask and CT

Use this command on a new registered crop. It needs no manual reference skeleton, benchmark cube or network call. It traces the mask, checks the full Ridge export, ranks complete paths and their contiguous windows, and supplies both integer and subvoxel paths for review. The detector defaults to native Ridge. The experimental three-axis mode is an alternative for inspecting data with weak orientation coverage. [Two-cube comparison](../AXIS_WINDOWS.md)

## Input and commands

Use the [pinned environment](../REPRODUCE.md). Run from the repository root. Supply a cubic binary `mask.npz` with a three-integer `shape` and flat uint8 `packed` array produced by `np.packbits(mask)`. The matching `ct.npy` must be a C-order ZYX cube of uint8 CT intensity in the benchmark convention, or uint16 converted by floor division by 257. Both describe the same full-resolution origin at isotropic 7.91 µm spacing. The maximum side is 512 voxels. The [Zarr importer](../ZARR.md) can prepare aligned inputs.

Replace the example cube name and dataset with your actual values. The name encodes scroll number, absolute Z, Y, X origin in voxels and side length. Confirm registration in your own viewer before passing the flag. The software cannot detect a wrong, shifted or mirrored image of identical dimensions. Each command needs a fresh output directory.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
name=s5_13497_01497_02497_256
python review/local_windows.py mask.npz ct.npy native-review \
  --name "$name" --dataset "$FULL_SCROLL_DATASET" --voxel-um 7.91 \
  --confirm-aligned --detector native --count 50
python review/local_windows.py mask.npz ct.npy three-review \
  --name "$name" --dataset "$FULL_SCROLL_DATASET" --voxel-um 7.91 \
  --confirm-aligned --detector three --count 50
python strips/local.py three-review/centers.json ct.npy three-strips
```

The default cap is 10. A queue can be shorter when there are fewer eligible predicted labels. The command fails without a queue if no path qualifies. Both detectors apply the same [window scoring and recentering](WINDOWS.md) and keep at most one suggestion per predicted label. Detector-specific IDs are local. Do not merge two queues by matching ID numbers. Keep generated files private where required by your source terms.

## What each output represents

- `full.nml` contains the checked, unselected integer paths in full-volume coordinates. The dataset name and origin come from your arguments.
- `windows.nml` contains the selected integer subpaths in ranked order, reusing the full export's tree and node IDs. Each retained edge is an original checked chord. The file is parsed again to verify coordinates, order, IDs and edges.
- `centers.json` is an **UNREVIEWED** sidecar for `windows.nml`. It holds local ZYX original and proposed coordinates. Every proposed point rounds back to its source voxel. The selected NML digest is `nml_sha256`, and the full NML is identified by `source_nml_sha256`. The CT digest covers your exact input NPY file. Use that same file with the strip renderer.
- `choices.json` records source IDs, zero-based half-open node ranges, endpoint spans, scores and endpoint resets. A reset retains the original endpoints if refinement would make the span shorter than 50 voxels.
- `frame.json` records inputs, origin, spacing, detector, model and prediction digests, and requested and returned counts. The renderer can decline either direction when the local data do not support a fit. A fitted ribbon still needs inspection.

## Round-trip check

For the following verification only, use the two [registered Scroll 5 TIFFs](../CT_DATA.md) and ScrollGT target data. The checker creates temporary NPY inputs, runs both local commands, verifies file digests, parses window NML, checks sidecar coordinates and compares both match radii at all three budgets to the [combined diagnostic](../scores/axis_windows.csv). It then calls the strip renderer and checks its provenance and trial count.

```sh
(cd review && python -B -m unittest test_local_windows -q)
python review/check_local_windows.py "$GT" "$CT"
```

| Scroll 5 cube, indexed by Z | Detector | Suggestions | Strict matches | Fitted directions / attempted |
|---|---|---:|---:|---:|
| 13497 | Native | 41 | 9 | 61 / 82 |
| 13497 | Three axes | 50 | 13 | 83 / 100 |
| 16997 | Native | 44 | 6 | 66 / 88 |
| 16997 | Three axes | 49 | 8 | 73 / 98 |

These counts are local replay checks. The example runs validate file compatibility and benchmark agreement, without measuring a ribbon's physical correctness.
