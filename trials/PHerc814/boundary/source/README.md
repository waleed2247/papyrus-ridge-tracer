# Inspect a local PHerc. 814 boundary

Use Python 3.12 in a clean environment from this source folder. The command below uses the example centre on segment 20250925182632. Choose the row and column of your own window, with at least five vertices on every side. Only native level-zero volume 20250804134230 is supported. Verify the scan identity and keep the original.

```sh
python -m pip install -r requirements.txt
python -B test_method.py
python -B inspect_rim.py /path/to/mesh.tifxyz /path/to/new-report --scan 20250804134230 --center 71 940 --online
```

Use a trusted plain TIFXYZ directory with only meta.json, x.tif, y.tif and z.tif. Do not remove masks or other safeguards to make an input fit. The online command requests public CT blocks for this region and can reveal their locations to the server. The mesh stays local. Use a new output directory outside the source. Open inspect.html and retain boundary.json with its coordinates and hashes.

Exit 3 means HOLD. Exit 0 means REVIEW. Both require manual inspection. Exit 2 means the check could not run. The program never writes to the source mesh.

This folder exposes the native operator and the fixed selection algorithms for inspection. Run the selection scripts, archived mode and full replays from the [complete distribution](../README.md#reproduce-the-study), which supplies the scan transforms, block ledger, selections and data. The scripts for selecting sites require original meshes. The precomputed replay works offline.
