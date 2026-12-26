# Repeat a 15.2 mm extension on PHerc. 139

Run commands from `continuation/production` unless indicated. Use Linux x86-64, Python 3.12, a fresh environment and new output paths. Only the benchmark runs need PyTorch. All processing here runs on CPU.

## Check the included results offline

Install NumPy and Pillow, then run `python audit.py`. It checks the tables against all 40 categorical panels. Run `python regions.py` for the exploratory size and count of contiguous errors in each direct fit. For a separate geometry calculation on regenerated predictions, use `check_direct.py` below.

## Start with a registered GrowPatch surface

If you already have the upstream wrapper's `run/surface`, the two disjoint masks and access to the public M7 volume, the optional refiner runs separately. It accepts a filled rectangular growth region on the right of a checked strip, surrounded by optional −1 padding. It expects native XYZ, scan 20250728140407, float32 TIFXYZ with a 47.46 µm step, a checked strip at least eight columns wide and a rectangle from 16 × 16 to 512 × 512. Confirm registration yourself if the metadata omits the scan. Do not feed it a raw 20-voxel GrowPatch grid. Use a new output directory for each run.

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0 PyYAML==6.0.3 tifffile==2026.12.12 Pillow==13.0.0 numcodecs==0.18.0
python -m unittest discover -v
# R points to the existing run directory, W to a separate writable workspace
python refine.py "$R/surface" "$R/known.png" "$R/area.png" "$W/m7/0" "$W/refined" \
  --mode smooth --download
```

This writes a new `surface.tifxyz` and `audit.json` with coordinate hashes, maximum displacement, seed count, calibration and M7 pins. No reference surface is required. Omit `--download` for offline use. Add `--pins m7-a.json` for trial A or use the corresponding file for another trial. The M7 reader rejects missing tiles, altered pinned chunks, insufficient calibration and collapsed normals. Inspect both surfaces before accepting a proposed edit. Smooth can move a vertex using its neighbors even when its own profile is ambiguous.

## Rebuild the benchmark

Follow [Rebuild and check the cases](../BENCHMARK.md#rebuild-and-check-the-cases) in the parent directory, through `verify_examples.py`. Keep that shell's absolute `WORK` and `UP` paths and return here. This generates 80 cases and verifies the upstream scoring code and published results. The five used here have layout `07_extend_side_k40_s320`. The upstream solver is at [54435f4](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). The scripts load upstream modules from that checkout.

```sh
W="$WORK"
python -m pip install numcodecs==0.18.0 tifffile==2026.12.12
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$UP:$UP/benchmark${PYTHONPATH:+:$PYTHONPATH}"
```

## Run VC3D and both corrections

The VC3D executable is a separate download. Verify its digest before extracting. If the release URL changes, obtain that same artifact from the [VC3D release archive](https://github.com/ScrollPrize/villa/releases). An arbitrary current build is a different experiment.

```sh
(
  set -e
  cd "$W"
  curl -fL -o VC3D.AppImage https://github.com/ScrollPrize/villa/releases/download/vc3d-archive-latest-454931750/VC3D-e5707e4-2026-11-23-linux-x86_64.AppImage
  echo '70bf59efe05366916a414dd372687ae0ca6a503c9ca0d5978c9f2f011f645e6b  VC3D.AppImage' | sha256sum -c -
  chmod +x VC3D.AppImage
  ./VC3D.AppImage --appimage-extract
)
APP="$W/squashfs-root/AppRun"
PREFIX=PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2
M7="https://vesuvius-challenge-open-data.s3.amazonaws.com/$PREFIX.zarr"
NORMAL="$W/normals"
```

Supply the official local normal grids at `$NORMAL` with `metadata.json` and the `xy`, `xz` and `yz` grid directories. For example, with s5cmd installed the following downloads the **entire** normal-grid store. Check the listing and free disk space first. A pre-existing complete copy can be reused.

```sh
mkdir -p "$NORMAL"
s5cmd --no-sign-request sync "s3://vesuvius-challenge-open-data/$PREFIX.normal-grids/*" "$NORMAL/"
```

The reported runs used a read-only local HTTP mirror of the public full-resolution M7 layer and a normal-grid cache with on-demand fetches. The example uses the public URL and local grids. A local mirror of the same data can be substituted. For exact single-level staging keep the original Zarr v2 group and array metadata and restrict the OME dataset list to level 0. The array is 20,974 × 6,621 × 6,621 in ZYX, with 192³ uint8 Blosc chunks. The small `m7-*.json` files pin the correction footprints only. They cannot replace the full inputs required by VC3D.

```sh
# Run one trial first. Each trial needs fresh output directories.
python trial.py "$UP" "$W" A --app "$APP" --normal "$NORMAL" --m7 "$M7"
for t in B C D E; do
  python trial.py "$UP" "$W" "$t" --app "$APP" --normal "$NORMAL" --m7 "$M7" || break
done
python direct_map.py "$W" "$W/direct.svg"
python check_direct.py "$W" --trials ABCDE > "$W/direct-check.csv"
```

[Trial letters](COMPLETE.md) preserve the order of the decisions. Inspect each `run/report.json` and `run/growpatch.log`. Check for a loaded level-0 normal grid, step 20, pitch 9.362 and no data errors. VC3D warned about missing store voxel size. The wrapper supplied the pitch explicitly. The paper's G scores and the outputs of your executable need not coincide. Keep your own unmodified run as the paired baseline.

`trial.py` calls [growpatch.py](growpatch.py), [fetch_support.py](fetch_support.py), [snap.py](snap.py) twice and [measure.py](measure.py) three times. It writes the baseline to `gp1` for A and `gpB` through `gpE` for B–E. To rerun the corrections alone, place a copy of the baseline directory in a fresh workspace and use `--reuse-growpatch --corrections-only`. Strict replay requires the exact tile inventory. If the generated geometry needs different tiles, `--new-footprint` records a new manifest for a separate run. Compare the XYZ hashes and input manifests before asserting a replication.

To check the operator export against trial A, use the exact same cached input and pinned M7 chunks. This comparison checks all XYZ of the TIFXYZ export, including the unchanged approved band.

```sh
R="$W/gp1/run"
python refine.py "$R/surface" "$R/known.png" "$R/area.png" "$W/m7/0" "$W/export-a" \
  --mode smooth --pins m7-a.json
python - "$W" <<'PYCODE'
from pathlib import Path
import sys
import numpy as np
from refine import read
w = Path(sys.argv[1])
with np.load(next((w/'smooth').glob('*.npz')), allow_pickle=False) as f:
    np.testing.assert_array_equal(read(w/'export-a/surface.tifxyz'), f['Q'])
print('Exact match')
PYCODE
```

## Run the CT-only methods

```sh
python ../fetch_edges.py "$W/cases" "$W/ct"
python continuous.py "$W/cases" "$W/ct" ../chunks.json "$W/fits"
python continuous.py "$W/cases" "$W/ct" ../chunks.json "$W/fits" --transport
python expand.py "$W/cases" "$W/ct" ../chunks.json "$W/extra" "$W/fits/expanded"
for m in pilot wide transport expanded; do
  case "$m" in
    transport) n=200 ;;
    expanded) n=12 ;;
    *) n=8 ;;
  esac
  python measure.py "$UP" "$W/cases" "$W/fits/$m" "$W/scored-$m" "$m" --chunk "$n" || break
done
python map.py "$W" "$W/errors.svg"
python crop_check.py "$W/cases" "$W/fits/transport" "$W/scored-transport" --global-check > "$W/transport-check.csv"
python crop_check.py "$W/cases" "$W/fits/expanded" "$W/scored-expanded" --expanded --global-check > "$W/expanded-check.csv"
# After both the direct trials and the CT-only runs
python report.py "$W" "$W/results"
diff -u ct.csv "$W/results/ct.csv"
diff -u direct.csv "$W/results/direct.csv"
```

The evaluator uses every forward point. The optional reverse-distance sample is reduced to one because the benchmark score uses only the forward direction. Chunk sizes control memory. Some CPU and library combinations can change floating-point ties. The independent global triangle search in the checks reports differences separately. Neither alternate search replaces the upstream score.

## Render registered CT and a common XY section

The comparison uses the prespecified A location. The default image uses level 2. This command adds 15 pinned native chunks for the boxed detail at z = 6792. It reads real scan intensities. Keep the data attribution with derived images.

```sh
python - "$W/ct" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, '..')
from fetch_edges import retrieve
for key, expected in json.loads(Path('inset.json').read_bytes()).items():
    retrieve(key, expected, Path(sys.argv[1]), False)
PY
N=0139_w056__07_extend_side_k40_s320__L0
python figure.py "$W/cases/$N" "$W/ct" ../chunks.json "$W/view.svg" \
  'VC3D GrowPatch' "$W/gp1/$N.npz" 'CT transport' "$W/fits/transport/$N.npz" \
  'GrowPatch + smooth' "$W/smooth/$N.npz" --native-pins inset.json
```

[Source and attribution](README.md#credits). No source images, meshes, upstream executables or predictions are bundled.
