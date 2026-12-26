# Three additional 15.2 mm regions on PHerc. 139

These are supplementary trials on the public benchmark meshes. They use the same 40 × 320 starting strip, 320 × 320 target, pitch, upstream cell size, normals and per-winding spacing as the five published long extensions. The origins are new. The original leaderboard does not include these trials.

We chose origins by reference validity, separation from the existing long windows and local coverage of the scan, normal grids and M7 cache. We kept the original mesh orientation and favored locations that could be run with few additional downloads. This is a convenience sample. The choice used neither the performance of a repair nor candidate solutions on the new targets. Coordinates are zero-based row and column of the 424 × 424 padded frame on the resampled benchmark mesh.

| Trial | Mesh | Frame origin | Target vertices also in older scored targets | Target vertices within 13 voxels of an earlier long strip or target |
|---|---|---|---:|---:|
| F | w056 | (347, 1013) | 0 | 23,366 near B |
| G | w058 | (893, 1044) | 0 | 5,005 near C |
| H | w059 | (903, 966) | 7,250 | 0 |

All three seed and target rectangles avoid the earlier five long seed and target rectangles on the same mesh. F and G also avoid all 80 earlier padded frames on their own meshes. Some previous short windows overlap H. Across windings the same CT region can contain distinct sheets or errors. A further 13,884 H target vertices lie within 13 voxels of G. This distance is only a proximity diagnostic between sampled vertices. Treat the trials as related windows and report H separately when describing new coverage. Geometry cannot certify physical sheet identity.

## Rebuild the cases

From the local directory, use the [PHerc. 139 replay](../REPLAY.md#rebuild-the-benchmark) through the pinned 80-case build. Set UP to the pinned upstream checkout, W to the original benchmark workspace and NEW to an unused output directory.

```sh
python new_cases.py "$UP" "$W/mesh" "$NEW"
cmp inventory.csv "$NEW/inventory.csv"
cmp ct-keys.json "$NEW/ct-keys.json"
python spatial.py "$W/cases" "$NEW/cases" > "$NEW/spatial.csv"
cmp spatial.csv "$NEW/spatial.csv"
```

The script checks the source and mesh hashes, rebuilds the grid and validates the full frame after two iterations of mask erosion. Every seed and target uses exactly the upstream side layout. The inventory includes the reference grid, seed and normal digests. The CT key lists come from the approved strips alone. Use the reference arrays only for checking and scoring. The solver's input includes the approved strip and binary footprint masks.

[Original data credits](../README.md#credits)
