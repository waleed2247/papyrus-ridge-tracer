#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then echo 'Usage: bash replay.sh NEW_FOLDER' >&2; exit 2; fi
mkdir -p "$1"
d=$(cd "$1" && pwd)
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
repo=https://raw.githubusercontent.com/praysimanjuntak/onesheet/b31533357aa4cba115859fa6005002cdd0aab821
plan=$repo/src/winding/plans/follow-hundred
get() {
    if [[ ! -f "$2" ]]; then
        curl -fsSL --retry 3 "$1" -o "$2.tmp"
        mv "$2.tmp" "$2"
    fi
}
python -m unittest discover -s . -p 'test_*.py'
get "$plan/hundred.csv" "$d/hundred.csv"
get "$repo/results/follow-forty.json" "$d/follow-forty.json"
python forty.py "$d/follow-forty.json"
python sections.py "$d/hundred.csv" "$d" --jobs 10
python branch.py "$d/hundred.csv" "$d" "$d/ct.json"
get "$repo/results/follow-referee-PHerc0139.json" "$d/onesheet.json"
python rank.py extract "$d/onesheet.json" "$d/observed.csv"
python rank.py write "$d/ct.json" "$d/observed.csv" "$d/queue.csv"
python lock.py "$d" > "$d/lock.json"
cmp lock.json "$d/lock.json"
get "$plan/hundred-truth.json" "$d/key.json"
python score.py "$d" "$d/key.json" > "$d/results.json"
cmp results.json "$d/results.json"
python field.py render "$d/hundred.csv" "$d" "$d/ct.json" "$d/review.html" --observed "$d/observed.csv" --short
python pack.py "$d" "$d/readers"
echo "Replay verified in $d"
