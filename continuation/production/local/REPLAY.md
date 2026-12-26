# Reproduce the local repair tests

Use Linux x86-64, Python 3.12, the [pinned reference evaluator and VC3D executable](../REPLAY.md) and a fresh output directory. Keep the toolchain and case layout fixed. All calculations here ran on CPU. The public score maps contain binary masks, not the input CT or mesh coordinates.

## Check the published tables

Run from `continuation/production/local`. No external scan or solver is required. The small check recomputes the totals, damaged and fixed counts, seam effects, distance bands, hashes shared across tables and the two decisions from the stored labels. It cannot establish that those labels correspond to physical sheets.

```sh
python -m pip install -r ../requirements.txt
python check.py
python plot.py /tmp/repair-map.svg
cmp changes.svg /tmp/repair-map.svg
```

## Five original trials

Use the [original replay](../REPLAY.md) to build the 80 reference cases, all five raw and smooth fits with their score maps, and the CT fits called wide and transport. Retain the absolute paths W for the benchmark workspace, UP for the pinned solver and APP for the verified VC3D AppRun. Return to this directory. The main edit reads only the three prediction grids per case. The scorer validates the paired raw and smooth inputs against their published digests and score maps. It computes the new surface score using the same upstream CPU code. The global check searches all triangles within a guaranteed bound using a separate numerical implementation.

```sh
set -e
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m unittest discover
PRED="$W/local-pred"
SCORES="$W/local-score"
python predict.py "$W" "$PRED"
cmp original/predictions.csv "$PRED/predictions.csv"
python verify.py "$W" "$PRED" > "$PRED/geometry.csv"
diff -u original/geometry.csv "$PRED/geometry.csv"
python score.py "$W" "$UP" "$PRED" "$SCORES" --jobs 3
python global_check.py "$W" "$PRED" "$SCORES" --jobs 2
python check.py --encode "$SCORES/masks.npz" > "$SCORES/masks.txt"
for f in scores.csv paired.csv bands.csv summary.csv global.csv global-paired.csv global-summary.csv masks.txt; do
  cmp "original/$f" "$SCORES/$f"
done
```

The operator export is separate. Use [one registered run](OPERATOR.md) to generate a reviewable TIFXYZ candidate. The [native view](SPLIT_VIEW.md) renders both previously reported split neighborhoods after prediction and scoring.

## Three further placements

First review the [selection and overlaps](NEW_CASES.md). The up-front [commit](https://github.com/waleed2247/papyrus-ridge-tracer/commit/be1d7c0825c4c1049b73bd2de3b457bb2612ddd6) fixed these origins before the three fits. The published benchmark has no GrowPatch score for them, so those columns are empty.

Use complete official M7 and normal-grid inputs, or a verified local mirror as in the original replay. M7 is the Zarr group URL or path for GrowPatch. LEVEL is the **local** M7 level 0 directory for the smooth correction. NORMAL is the official normal-grid directory. The bounded support files pin only the latter correction's M7 samples. They do not replace the volume used by VC3D. The CT predictors use the [separate 128-chunk manifest](new-ct.json) at CT level 2, collected from approved strip bounds. The CT download step checks each hash and supports `--offline` with a populated cache.

```sh
NEW="$W/long-supplement"
python new_cases.py "$UP" "$W/mesh" "$NEW"
cmp inventory.csv "$NEW/inventory.csv"
cmp ct-keys.json "$NEW/ct-keys.json"
python spatial.py "$W/cases" "$NEW/cases" > "$NEW/spatial.csv"
cmp spatial.csv "$NEW/spatial.csv"
python ct_fits.py "$NEW"
LEVEL="$W/repair-m7/0"
for t in F G H; do
  python new_grow.py "$UP" "$NEW" "$APP" "$NORMAL" "$M7" "$t"
  python new_predict.py "$NEW" "$LEVEL" "$t" --download
done
python score_new.py "$NEW" "$UP" "$NEW/scores" --jobs 3
python score_new.py "$NEW" "$UP" "$NEW/scores" --jobs 2 --global-check
python check.py --encode "$NEW/scores/masks.npz" > "$NEW/scores/masks.txt"
for f in scores.csv paired.csv bands.csv summary.csv geometry.csv global.csv global-paired.csv global-summary.csv masks.txt; do
  cmp "additional/$f" "$NEW/scores/$f"
done
python overlap.py "$W/cases" "$NEW" > "$NEW/overlap.csv"
cmp additional/overlap.csv "$NEW/overlap.csv"
```

The supplementary scoring script reuses a label map only if the geometry hash is identical within the same trial. Each label is charged to every relevant arm. The five maps in each masks.txt record are in the order raw errors, smooth errors, local errors, changed vertices versus smooth and the edit boundary. The masks use 320 rows × 320 growth columns, NumPy packbits, zlib compression and base64. If hashes differ on your machine, report the actual counts and software versions. Do not silently substitute the published maps.
