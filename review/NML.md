# Editable fiber seeds for WEBKNOSSOS

Use the exporter after tracing to inspect short candidate paths in the original scroll CT. Each tree is marked **UNREVIEWED** and includes the cube, source label ID and unique seed number. One predicted ID can produce several trees. Inspect each path before extending it, especially at contacts. Never infer a join from matching IDs alone.

## Reproduce the check

Use the same numerical environment as the tracer and set `GT` to the [pinned ScrollGT checkout](https://github.com/jonmarrs/scrollgt/tree/cd496a298e277aeabfc3ede83304f8df869ecc76). Run from the review directory. The command below uses the archived v2 for its original counts. For v2.1 change the script path to `../portable/ridge2/trace_v2.py`. The temporary directory keeps the example separate from any existing predictions.

```sh
set -eu
: "${GT:?Set GT to the ScrollGT checkout}"
cube="$GT/data/fibers_s5_13497_01497_02497_256"
work=$(mktemp -d)
python ../ridge2/trace_v2.py "$cube/mask.npz" "$work/run"
python to_nml.py "$cube" "$work/run" "$work/review.nml" --dataset scroll5-review-example
PYTHONPATH="$GT/src" python check_nml.py "$cube" "$work/run" "$work/review.nml" --dataset scroll5-review-example
python test_nml.py -v
```

With an existing run, pass its directory in place of `"$work/run"` and skip the tracing command. The exporter requires the original `mask.npz`, `meta.json`, `labels.npy` and matching `unresolved.npz`. Keep each prediction pair together. The foreground check catches a wrong cube but cannot detect every mixed run. No reference skeleton, network, GPU or WEBKNOSSOS account is needed for this check.

## Use on a real volume

Replace the example dataset name in both commands with the exact WEBKNOSSOS full-scroll dataset name. Use a new output filename. Check the scroll, origin and voxel size against the actual dataset first. The exporter adds the cube origin to local ZYX indices and writes absolute XYZ voxel coordinates with explicit micrometer units. It performs no registration, resampling or crop adjustment. A cropped local dataset or another scan grid will give a displaced annotation.

Use a fresh private annotation on an authorized, matching dataset. Use [Import NML](https://docs.webknossos.org/webknossos/skeleton_annotation/import_export.html) to merge the file into that annotation. Inspect several locations against CT before accepting any seed. The exporter itself never uploads data. Preserve the original NML for verification and save edits separately.

## Selection and safety checks

1. Verify exact positive foreground against the shipped mask. Remove unresolved voxels and split each positive ID into face-connected components.
2. Slice along the longest bounding-box axis. Select a voxel at maximum 3D Euclidean depth in each section, breaking ties toward the section centroid. Break the chain at sections with multiple 4-connected islands, coordinate jumps above two voxels, or any unsafe connecting box.
3. Retain runs of at least 24 sections by default. Change this editing preference with `--minimum`. Shorten the control-point list only when the new chord stays within one voxel per coordinate of the selected centers at every section and spans at most eight sections.
4. Require the **entire inclusive voxel box** between every two endpoints to lie inside one resolved positive ID. This deliberately drops some valid diagonal and curved paths. The reader repeats the box check after parsing the NML with [ScrollGT skeleton_io](https://github.com/jonmarrs/scrollgt/blob/cd496a298e277aeabfc3ede83304f8df869ecc76/src/scrollgt/fibers/skeleton_io.py). It also checks frame metadata, graph order and counts, and source IDs.

The guard checks the predicted volume. A resolved ID can still combine different physical fibers. Broad contacts can appear as a single island. The paths omit many tips and short fragments. Avoid using their count or summed length as a biological estimate or leaderboard metric. The exporter rejects volumes above 512 per side, ID values above one million and invalid frame metadata. It skips connected-component boxes above four million voxels and records their count in `skipped_large_boxes`.

## Two real-data round trips on the original v2

Both source runs were already frozen before developing this optional exporter. The table reports the unedited output with default settings and the example dataset name. The counts measure transport integrity only.

| ScrollGT cube | Unresolved voxels excluded | IDs represented | Trees | Nodes | Edges verified |
|---|---:|---:|---:|---:|---:|
| s5_13497_01497_02497_256 | 79,830 | 261 | 316 | 3,256 | 2,940 |
| s5_16997_03997_04497_256 | 115,944 | 179 | 209 | 2,290 | 2,081 |

Output SHA-256 values in table order, with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0

```text
6252499e8dfcaf2a44b496a045c05530476df2fdfcbd2e5b8807e26850c5c883
13f70dd290151a87aa6026ec674aa7b65c1659ffd4529d030cca9a192200cb5b
```

These files follow the [WEBKNOSSOS NML format](https://docs.webknossos.org/webknossos/data/nml.html). The tests exercised the ScrollGT reader locally. Live WEBKNOSSOS import and human review remain untested. [VC3D fiber collections](https://github.com/ScrollPrize/villa/blob/54e1f07ad8097953035351f4b1db834ee1d59c99/volume-cartographer/docs/fiber-collections.md) use a separate native transfer format and volume binding. These scripts do not create a VC3D store or assign a volume identity.

## Optional VC3D v4 transfer

`to_vc3d.py` converts verified unedited NML trees into one **unbound** v4 fiber JSON file each. Set `VILLA` to [this Villa checkout](https://github.com/ScrollPrize/villa/tree/54e1f07ad8097953035351f4b1db834ee1d59c99). Continue in the same shell after the preceding reproduction example.

```sh
: "${VILLA:?Set VILLA to the Villa checkout}"
PYTHONPATH="$VILLA/vesuvius/src:$GT/src" python to_vc3d.py \
  "$cube" "$work/run" "$work/review.nml" "$work/transfer" \
  --dataset scroll5-review-example --seed 1 2
```

Replace `1 2` with the selected tree numbers from the original NML, or omit `--seed 1 2` to export every tree. The converter checks the whole NML before selecting any trees. Both line and control-point lists use the same absolute XYZ voxels. Each file gets a deterministic UUID derived from its seed name, spacing and geometry. No direction family, optimizer history, approval, branch relationship or volume binding is inferred.

The converter reads each saved file with [Villa's Python parser](https://github.com/ScrollPrize/villa/blob/54e1f07ad8097953035351f4b1db834ee1d59c99/vesuvius/src/vc3d_fiber_format/__init__.py) and checks the version, UUID and both point lists before releasing the directory. All 525 files and 5,546 control points from the two example cubes passed this check. Subset exports of trees 1 and 2 were byte-identical to their corresponding files from the full run. The C++ object-store importer and interactive viewer remain untested.

For a local review with Villa installed, follow [Villa's ingestion guide](https://github.com/ScrollPrize/villa/blob/54e1f07ad8097953035351f4b1db834ee1d59c99/vc_object_store/docs/ingestion.md). Use a fresh private store, inspect any ingest errors and attach the store in VC3D. For the isolated working directory above the command is

```sh
vc_object_ingest --db "$work/review.vcobj" --author reviewer --fiber "$work/transfer"
```

Unbound objects will stay out of overlays until the reviewer links them to a matching volume. Verify the original scan, voxel size, axes and full-scroll origin before binding. Use a scale of one only on the identical full-resolution voxel grid. Keep this review store separate from production annotations.
