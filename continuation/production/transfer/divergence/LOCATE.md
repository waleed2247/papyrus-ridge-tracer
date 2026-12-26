# Find a place to inspect on two registered surfaces

Run [locate.py](locate.py) locally with Python 3.12, NumPy and tifffile. It reads two predictions, prints JSON and leaves both meshes untouched. No scan download, reference mesh or scoring package is needed.

```sh
python locate.py FIRST.tifxyz SECOND.tifxyz --seed-columns 40 --spacing 12.734472696957065
```

Replace both numbers for your data. The seed is the number of checked columns on the left. Spacing is the nominal **sheet-to-sheet distance in isotropic voxels**, distinct from the sampling interval along the mesh. The example numbers apply to the PHerc. 332 test at L2.

- Supply corresponding grids in the same scan, voxel frame, orientation and parameterization. The first grid supplies the normals. Swapping inputs can change the result. Registration is the operator's responsibility. The tool checks common metadata when available, exact seed equality and local geometry. These checks cannot establish correspondence by themselves.
- Each input may be a TIFXYZ directory with x.tif, y.tif, z.tif and meta.json (format tifxyz and two positive scale entries), a .npy array, or a .npz archive with an explicit --first-key or --second-key. Use float32 or float64 arranged as rows × columns × XYZ, with nonnegative coordinates. Use only trusted local files.
- The active footprint must be a filled rectangle with identical checked left bands at least two columns wide and growth of at least 11 × 11. Exterior padding must be complete (−1, −1, −1) triplets. Masks must match. Use --trim-padding only if the same rectangle is stored with different exterior padding. No interpolation or alignment is performed. Sharp bends, folds or inconsistent grid directions can cause rejection.

Read **crossed** first. A true value identifies the first column where the median absolute normal gap in an 11 × 11 growth neighborhood reaches half a sheet. A false value gives only the maximum-gap fallback for inspection. Even identical grids have a maximum. Skipping a mark is reasonable. Neither output certifies sheet identity. The top-level row and column are zero-based within the active rectangle. Each candidate has its own source indices and XYZ in the input frame. Inspect both on CT and follow the checked sheet. Neither point nor their midpoint is a verified correction.

## Reproduce one example

From this directory after the [43-window replay](README.md), run the following.

```sh
python locate.py "$W/fits43/fresh_030.npz" "$W/pairs/fresh_030/run/surface" \
  --first-key wide --trim-padding --seed-columns 40 --spacing 12.734472696957065
python -m unittest test_locate
python test_locate.py --replay "$W/fits43" "$W/pairs"
```

Expect row 15, column 47 and a median gap of 7.83738 voxels against a 6.36724 threshold. The padded second grid uses source row 67 and column 59. The replay checks row, column, crossing and median gap to published precision for every window. These tests cover one short-growth experiment on PHerc. 332. Utility on other geometries and with human readers remains untested.
