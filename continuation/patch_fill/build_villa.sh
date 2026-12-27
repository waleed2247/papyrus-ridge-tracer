#!/usr/bin/env bash
# Build locally in the wrapper directory. Do not commit the generated library.
# Linux, GNU g++ and bash, sha256sum, curl, Eigen, Ceres, OpenCV core + imgproc.
# Debian 13 packages: g++ curl libceres-dev libopencv-core-dev libopencv-imgproc-dev
set -euo pipefail
cd "$(dirname "$0")"
revision=9adb258d71716921549a73e20a0c6a15cc195cf9
base="https://raw.githubusercontent.com/ScrollPrize/villa/$revision/volume-cartographer/core"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/vc/core/util"
curl -fsSL --retry 3 "$base/include/vc/core/util/InpaintSurface.hpp" -o "$work/vc/core/util/InpaintSurface.hpp"
curl -fsSL --retry 3 "$base/src/InpaintSurface.cpp" -o "$work/InpaintSurface.cpp"
(
    cd "$work"
    sha256sum -c - <<'SUMS'
098cc3f740eb9da327713fb226d2ed8e5c61ebf0100f875e3db165b587b7e376  InpaintSurface.cpp
cd3e9812d0858eb04b46f1b2bbcb4a02f0a917bad30994c12c24695253dcc008  vc/core/util/InpaintSurface.hpp
SUMS
)
g++ -O3 -std=c++17 -fPIC -shared -I"$work" -I/usr/include/opencv4 -I/usr/include/eigen3 \
    villa_inpaint.cpp "$work/InpaintSurface.cpp" \
    -lceres -lopencv_imgproc -lopencv_core -lglog -o "$work/libvilla_inpaint.so"
mv "$work/libvilla_inpaint.so" ./libvilla_inpaint.so
