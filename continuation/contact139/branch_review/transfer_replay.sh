#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then echo "Usage: bash transfer_replay.sh NEW_FOLDER" >&2; exit 2; fi
mkdir -p "$1"
w=$(cd "$1" && pwd)
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
places=https://tauil-abd-elilah.github.io/spiral-fit-repair/places
base=https://raw.githubusercontent.com/praysimanjuntak/onesheet/b31533357aa4cba115859fa6005002cdd0aab821
get() {
    if [[ ! -f "$w/$2" ]]; then
        curl -fsSL --retry 3 "$1" -o "$w/$2.part"
        mv "$w/$2.part" "$w/$2"
    fi
}
get "$base/src/winding/plans/follow-hundred/hundred.csv" hundred.csv
for f in PHerc0139_all_places.csv PHerc1451_all_places.csv places_fibres_through_P.csv; do
    get "$places/$f" "$f"
done
python transfer_draw.py "$w"
python transfer.py "$w" "$w/run"
python transfer_score.py "$w" "$w/run" > "$w/results.json"
cmp transfer_results.json "$w/results.json"
cmp transfer_calls.csv "$w/run/calls.csv"
echo "Verified transfer results in $w"
