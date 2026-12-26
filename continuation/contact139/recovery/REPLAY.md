# Replaying contact recovery

For the two registered samples, start with the [public replay](PUBLIC.md). It reconstructs the selected walks, fits the surfaces and checks the scores. The historical steps below cover the development set, original exclusions and first experiment.

Run from `continuation/contact139/recovery` in a clean checkout. Use a fresh output path. The runs used CPython 3.12, NumPy 2.3.5, SciPy 1.17.0, tifffile 2026.12.12, requests and OpenCV 4.12.0. The fitter has no OpenCV dependency. The evaluator uses it for interpolation. Keep the fitting and evaluation directories separate. Check your environment with the synthetic test first.

```sh
export PYTHONPATH="$(cd .. && pwd):$(cd ../../production/transfer/divergence/ct_route && pwd)${PYTHONPATH:+:$PYTHONPATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python test_recover.py
W=$(mktemp -d)
```

## Refit the development set

You need the original start file and matching CT cache from the [blind run](../README.md#rebuild-the-predictions). Set `STARTS` to the original development CSV and `CACHE` to its CT cache. The solver sees only the seed and CT in either arm. Set `EVAL` to a trusted local copy of AndreasHad's original evaluation directory. It contains `contact_score.py` and `fibres12.npz`.

```sh
python trial.py "$STARTS" "$CACHE" "$W/dev"
PYTHONPATH="$EVAL:$PYTHONPATH" python evaluate.py "$W/dev" 12 dev_lock.json \
    --traces "$EVAL/fibres12.npz" --output "$W/dev.csv"
```

The fitter stores standard VC3D TIFXYZs in two separate directories, `base` and `recovered`. Both keep integer seed XYZ, float32 positions and -1 masks in scan 20250728140407. Inspect the candidate alongside the original. Neither arm edits the input.

## Rebuild the registered sample

Use the pinned v22 SQLite main file (about 1.26 GB, excluding the live WAL). If the hosted store changes, use a matching snapshot. A hash failure means the selection cannot be faithfully replayed with that file. The original development CSV is needed for spatial exclusions. The procedure uses the [team's scale convention](https://github.com/ScrollPrize/villa/blob/54e1f07ad8097953035351f4b1db834ee1d59c99/vc_object_store/docs/transforms.md#L143-L147).

```sh
python download_anno.py "$W/labels.vcobj"
curl -fL https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/transforms/20260102150214-to-20250728140407-r2/fit/transform.json -o "$W/r2.json"
curl -fL https://tauil-abd-elilah.github.io/spiral-fit-repair/places/PHerc0139_all_places.csv -o "$W/catalog.csv"
python draw.py "$W/labels.vcobj" "$W/r2.json" "$W/catalog.csv" "$STARTS" "$W/draw"
cmp draw.json "$W/draw/receipt.json"
```

The UUID and places are used only in the selector. `ordered_paths` hashes the concatenated little-endian float64 XYZ arrays in start order. A changed ZIP implementation may affect the NPZ hash. Investigate discrepancies before fitting. The test paths and the private mapping are for scoring. Transfer only `starts.csv` to the fitting stage.

## Reproduce the paired predictions

This streams about 10 GiB of uncompressed CT blocks over the network, reusing memory from case to case. To retry an interrupted transfer, use the identical command and output path. Each per-case JSON records the CT block hashes, geometry, timings and XYZ digests. The lock hashes each sorted CT block manifest and verifies masks and anchors. For a new experiment, record the prediction lock **before** loading the test paths. For this replay, compare with the published lock.

```sh
python stream.py "$W/draw/starts.csv" "$W/new" --jobs 14
python evaluate.py "$W/new" 20 "$W/replay_lock.json"
cmp predictions.json "$W/replay_lock.json"
PYTHONPATH="$EVAL:$PYTHONPATH" python evaluate.py "$W/new" 20 predictions.json \
    --traces "$W/draw/test.npz" --output "$W/new.csv"
```

The scoring wrapper calls AndreasHad's original walk and checks each event using its unrounded sample index. `over` is the first sample strictly more than 4.5 voxels from the interpolated surface. `edge` records the last supported point before the boundary. `walk_end` records the last sample when the supplied trace ends first. These last two distances are lower bounds. The 240-voxel registered walks support only about 2.24 mm. `hole` would stop at the last supported sample before missing coverage. A return never erases an excursion.

The results CSV records proposed mesh angles, even for refusals. The delivered geometry in refused cases is the original. Patch timing excludes downloads, geometry checks, file I/O and human review. Repeated wall-clock times will differ. Rebuilding the development experiment and auditing all exclusions requires the original starts. The public replay uses a separate scorer for the registered walks.
