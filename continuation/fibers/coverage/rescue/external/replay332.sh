#!/usr/bin/env bash
# From this directory, after the setup in REPLAY332.md. No output path may already exist.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
w=${1:?provide the absolute work directory from REPLAY332.md}
[[ $w = /* && -d $w && -f $w/link_windings.py && -f $w/onesheet-clean.zip ]]
link="$w/link_windings.py"

python atlas332.py "$w/atlas.parquet" "$w/a55" --ranges
python atlas332.py "$w/atlas.parquet" "$w/a45" --band 4500 5500
python graph332.py "$w/graph-cache" "$w/g"
python next332.py "$w/graph-cache" "$w/n" "$w/a45" "$w/a55" "$w/g"
python next332.py "$w/graph-cache" "$w/l" "$w/a45" "$w/a55" "$w/g" --lower "$w/n"
cmp atlas4500.csv "$w/a45/manifest.csv"
cmp atlas5500.csv "$w/a55/manifest.csv"
cmp graph5500.csv "$w/g/manifest.csv"
cmp next5500.csv "$w/n/manifest.csv"
cmp next4500.csv "$w/l/manifest.csv"

python tracks332.py "$w/tracks" 4500 5500 "$w/b45"
python tracks332.py "$w/tracks" 5500 6500 "$w/b55"
python tracks332.py "$w/tracks" 5000 6000 "$w/middle"
python track_audit.py "$w/b45" "$w/b55" "$w/middle" > "$w/track_pins.csv"
cmp track_pins.csv "$w/track_pins.csv"
python overlap_audit_full.py "$w/b45" "$w/b55" "$w/middle" > "$w/overlap.json"
cmp overlap_audit_full.json "$w/overlap.json"

predict_ct() {
    local cases="$1" suffix="$2" pin="$3"
    shift 3
    python predict332.py "$w/$cases" "$w/ct" "$w/p$suffix" --pins "ct$pin.json" "$@"
    cmp "pilot$pin.csv" "$w/p$suffix/predictions.csv"
}
predict_ct a45 45 4500
predict_ct a55 55 5500
predict_ct g _graph _graph --expand graph_5500_022
predict_ct n _next _next
predict_ct l _lower _lower --expand next_4500_011
python measure332.py controls "$w/a45" "$w/r45"
python measure332.py controls "$w/a55" "$w/r55"

check_fit() {
    local pred="$w/$1" band="$w/$2" name="$3"
    python run_cutter.py "$pred/patches" "$pred/cutter.csv" --kit "$w/onesheet-clean.zip" --cache "$w/field" --invalid-border
    python screen332.py "$pred" "$band" "$link" "$w/$name.csv"
    cmp "$name.csv" "$w/$name.csv"
}
check_fit p45 b45 screen45
check_fit p55 b55 screen55
check_fit p_graph b55 screen_graph
check_fit p_next b55 screen_next
check_fit p_lower b45 screen_lower
check_fit r45 b45 reference45
check_fit r55 b55 reference55
for tag in 45 55; do
    python screen332.py "$w/p$tag" "$w/middle" "$link" "$w/moved$tag.csv"
    cmp "moved$tag.csv" "$w/moved$tag.csv"
done
for tag in next lower; do
    python growth332.py "$w/screen_$tag.csv" "$w/flags_$tag.csv"
    cmp "flags_$tag.csv" "$w/flags_$tag.csv"
done
python phases332.py "$link" "$w/b45" "$w/b55" "$w/middle" "$w/p45" "$w/p55" "$w/p_graph" "$w/p_next" "$w/r45" "$w/r55" "$w/phases.csv"
cmp phases.csv "$w/phases.csv"
python rotations332.py "$link" "$w/b45" "$w/p_lower" "$w/phases_lower.csv"
cmp phases_lower.csv "$w/phases_lower.csv"
python stable332.py "$w/screen_lower.csv" "$w/phases_lower.csv" "$w/stable_lower.csv"
cmp stable_lower.csv "$w/stable_lower.csv"

score_ct() {
    python measure332.py score "$w/$1" "$w/p$2" "$w/screen$2.csv" "$w/solver" "$w/scores$2.csv"
    cmp "scores$2.csv" "$w/scores$2.csv"
}
score_ct a45 45
score_ct a55 55
score_ct g _graph
score_ct n _next
score_ct l _lower
python tally332.py > "$w/tallies.csv"
cmp tallies.csv "$w/tallies.csv"
python support_plot.py > "$w/support.svg"
cmp support.svg "$w/support.svg"
echo 'Reproduced PHerc. 332 tables and map.'
