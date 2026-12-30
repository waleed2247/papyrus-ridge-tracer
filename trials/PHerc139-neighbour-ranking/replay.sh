#!/usr/bin/env bash
# Run from the extracted project root. CACHE is a pinned repository or reusable data directory.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cache=${1:-cache}
out=${2:-run}
mkdir -p "$cache"
mkdir "$out"
g++ -O3 -std=c++17 -fPIC -shared src/triangles.cpp -o src/triangles.so
python3 src/acquire.py "$cache"
python3 src/surface.py "$cache" "$out/fields" --jobs 3
python3 src/extra_fields.py "$cache" "$out/fields"
python3 src/rank.py "$cache" "$out/fields" "$out"
python3 src/test_vertex.py
python3 src/vertex.py --cache "$cache" --pins src/pins.json --out "$out/vertex" --workers 2
cp "$out/vertex/vertex.csv" "$out/vertex/vertex-summary.json" "$out/"
python3 src/check.py "$cache" "$out/fields" "$out" | tee "$out/checks.json"
python3 src/compare.py replay "$out"
