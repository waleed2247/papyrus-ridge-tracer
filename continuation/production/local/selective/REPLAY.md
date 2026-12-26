# Reproduce the selective comparison

From this directory, `python report.py` checks the published tables with the standard library. It checks arithmetic and case counts. To regenerate and score the meshes, follow the steps below. Use new output directories. No external review times are included.

## Inputs

Start from the [eight registered GrowPatch runs](../REPLAY.md) with the exact published geometry. Retain the two workspace paths W (A to E) and NEW (F to H), the M7 level 0 cache LEVEL and reference arrays. The new methods need no CT volumes or prior CT predictions. Use Python 3.12 and the [production dependencies](../../requirements.txt) plus PyYAML. Set the paths below to absolute paths. PRED will hold the new meshes and results. The blender needs space for one temporary foreground box at a time (under 700 MB in this run).

```sh
set -eu
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m unittest discover
git clone https://github.com/udemex10/vesuvius-surface-patches.git "$UDEME"
git -C "$UDEME" checkout d3c61e784fad8b75001ce43e18de0d3cb8fb5856
SCRIPTS="$UDEME/growpatch-blend/scripts"
mkdir "$PRED"
```

The foreground wrapper verifies all three upstream Python sources (normalized line endings and final newline). It uses the upstream shared mode and 32-voxel spacing explicitly. Each real M7 chart has its full sample neighbourhood. Unused bounding-box corners are not read by any chart. Normalization requires a peak of 255. The additional strip-support manifest below pins every M7 chunk used on the matched strips. Fetch missing public chunks with the following command.

```sh
python - "$LEVEL" <<'PY'
import json,sys
from pathlib import Path
sys.path.insert(0,'../..')
from fetch_support import fetch
level=Path(sys.argv[1])
pins=json.loads(Path('results/strip_support.json').read_text())
for key in pins:
    fetch(level,key,pins)
PY
```

## Run and score

```sh
for t in A B C D E F G H; do
    base="$W"
    case "$t" in F|G|H) base="$NEW" ;; esac
    gp="$base/gp$t"
    if [ "$t" = A ]; then gp="$base/gp1"; fi
    python predict_review.py "$gp/run" "$LEVEL" "$PRED/full$t" --trial "$t"
    python evaluate.py "$t" "$base" "$PRED" "$PRED/score$t"
done
for t in A C D; do
    gp="$W/gp$t"
    if [ "$t" = A ]; then gp="$W/gp1"; fi
    python predict_review.py "$gp/run" "$LEVEL" "$PRED/strip$t" --trial "$t" --strip
    python compare_blend.py "$SCRIPTS" "$gp/run" "$LEVEL" "$PRED/blend$t"
    python evaluate.py "$t" "$W" "$PRED" "$PRED/sstrip$t" --strip --scripts "$SCRIPTS"
done
python report.py --pred "$PRED" --out "$PRED/results"
cmp results/strip_support.json "$PRED/results/strip_support.json"
cmp results/versus_blend.csv "$PRED/results/versus_blend.csv"
```

Compare full.csv and strip.csv including hashes, excluding the seconds column. Elapsed times in summary.csv and details.json will also vary. Each task uses its own harvest of M7 votes for bias calibration. On strip A the dense smoother raised its low-vote exception. The replay retains raw geometry for that control, following the same abstention policy as the frozen selector. The wrapper also casts memory-map dimensions to Python integers for NumPy header compatibility. Neither change altered the locked rule or any solver.

Geometry validation uses the original label arrays, their pinned hash and a subsequent repeat check on reference normals and spacing in reference.json. All full raw and coherent error counts, uncovered counts, connected areas and failure flags must match the older global projection tables. Paired results include every target site. Extra dense substeps are never counted as additional observations. For a timed trial, see [CLOCK.md](CLOCK.md).
