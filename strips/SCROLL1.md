# Scroll 1 spiral as a secondary geometric check

This optional reference uses the [public generation-19 spiral](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/segments/20260926044226-spiral-output-generation-19/mesh/20260926044226-on-20230205180739-7.91um.tifxyz/meta.json) exported onto the 7.91 µm scan `20230205180739`. It is a fitted surface with incomplete winding metadata. Its independence from the features being evaluated is unknown. Interpret the results separately from manually verified annotations.

## Rebuild the local triangles

From the repository root, use the pinned Python environment and Pillow 13.0.0. The four public source files total 984,295,647 bytes. The script checks their sizes and SHA-256, maps the uncompressed TIFFs read-only and searches in bands. Reuse the source directory with `--offline` to prohibit network access. Use a fresh destination.

```sh
python -m pip install Pillow==13.0.0
python strips/scroll1.py ../s1-mesh ../triangles-s1
```

Append `--ct ../ct` to reproduce the intensity profiles below after [fetching the CT cubes](../CT_DATA.md). The optional check leaves the geometry unchanged.

## Frame and limitations

The TIFFs have 1,173 rows and 69,925 columns. The upstream JSON retains a 956 × 56,913 source grid, 9.6 µm fit metadata and rotation information. We read the actual X, Y and Z coordinate images as full-resolution voxel coordinates without applying another rotation, scale or registration. Grid axes describe surface traversal. In this export increasing row usually decreases scan Z. Neighboring nodes are about 20 voxels apart.

For each cube, keep quads with all four vertices inside its 40-voxel margin. Require each boundary edge to measure 10–30 voxels, each corner cross product to have norm above 100 square voxels, and each unit corner normal to have dot product above 0.5 with the first. Split at the upper-left to lower-right diagonal. The NPZ stores cube-local `mesh_zyx`, indexed `faces`, `triangles_zyx`, `normal_zyx` and full-scroll `origin_zyx`. As in the Scroll 3 reader, `winding` is the local vertex-connected component ID per triangle. Component numbers do not encode global turn order. Gaps and cropped boundaries may split a physical surface into several IDs.

| Cube | Triangles | Components | Interior centroids | Mean intensity peak offset (voxels) |
|---|---:|---:|---:|---:|
| `s1_00497_01497_03997_256` | 9,344 | 28 | 2,200 | +5 |
| `s1_00497_02497_02997_256` | 6,350 | 18 | 1,974 | +4 |
| `s1_00997_02497_02997_256` | 7,250 | 22 | 2,092 | +4 |
| `s1_08997_02997_02497_256` | 8,098 | 21 | 2,197 | +4 |
| `s1_10997_02997_02997_256` | 5,908 | 19 | 1,632 | +3 |

Each profile averages trilinear CT samples at integer offsets −25 through +25 voxels along the triangle normals, using only centroids at least 25 voxels from all cube boundaries. Positive follows the cross product in stored ZYX order. A consistently nearby intensity peak supports local plausibility. Its offset can reflect tissue depth, the traced interface or registration error. It cannot certify exact alignment, physical sheet identity or subvoxel precision. We applied no offset correction.

Scroll 1 data come from EduceLab-Scrolls, © EduceLab/The University of Kentucky. Credit the Vesuvius Challenge surface contributors. Follow the [source terms and citations](../CT_DATA.md) for cropped and triangulated derivatives.
