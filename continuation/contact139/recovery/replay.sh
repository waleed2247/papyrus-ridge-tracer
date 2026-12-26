#!/usr/bin/env bash
# Rebuild the registered tests from public sources. No private evaluator files.
set -eu
if [ "$#" != 2 ]; then
  echo "Usage: bash replay.sh OUTPUT_DIR inputs|first|second|both" >&2
  exit 2
fi
case "$2" in
  inputs|first|second|both) ;;
  *) echo "Unknown mode" >&2; exit 2 ;;
esac
mkdir -p "$1"
W=$(cd "$1" && pwd)
cd "$(dirname "$0")"
export PYTHONPATH="$(cd .. && pwd):$(cd ../../production/transfer/divergence/ct_route && pwd)${PYTHONPATH:+:$PYTHONPATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python test_recover.py
if [ ! -e "$W/inputs" ]; then
    python download_anno.py "$W/labels.vcobj"
    if [ ! -f "$W/r2.json" ]; then
        curl -fL --retry 3 https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/transforms/20260102150214-to-20250728140407-r2/fit/transform.json -o "$W/r2.json"
    fi
    if [ ! -f "$W/catalog.csv" ]; then
        curl -fL --retry 3 https://tauil-abd-elilah.github.io/spiral-fit-repair/places/PHerc0139_all_places.csv -o "$W/catalog.csv"
    fi
    python public_walks.py "$W/labels.vcobj" "$W/r2.json" "$W/catalog.csv" "$W/inputs"
fi
python - "$W/inputs" <<'PY'
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
for sample in ('draw','second'):
    d=Path(sys.argv[1])/sample
    receipt=json.loads(Path(sample+'.json').read_text())
    if sha256((d/'starts.csv').read_bytes()).hexdigest()!=receipt['starts']:
        raise SystemExit('Invalid start list')
    with np.load(d/'test.npz',allow_pickle=False) as z:
        key=sha256(b''.join(z[str(i)].astype('<f8').tobytes() for i in range(1,21))).hexdigest()
    if key!=receipt['ordered_paths']:
        raise SystemExit('Invalid paths')
    if sample=='second' and sha256((d/'guide.csv').read_bytes()).hexdigest()!=receipt['guide_sha256']:
        raise SystemExit('Invalid guides')
    print('Verified 20 walks:',sample)
PY
if [ "$2" = first ] || [ "$2" = both ]; then
    python stream.py "$W/inputs/draw/starts.csv" "$W/first" --jobs 14
    python public_score.py draw "$W/first" "$W/inputs/draw/test.npz" "$W/first.csv"
fi
if [ "$2" = second ] || [ "$2" = both ]; then
    python stream.py "$W/inputs/second/starts.csv" "$W/second" --jobs 20
    python guide.py "$W/second" "$W/inputs/second/guide.csv" "$W/guided"
    python public_score.py second "$W/second" "$W/inputs/second/test.npz" "$W/second.csv" --guided "$W/guided"
fi
