# Reproduce the PHerc. 332 experiment

Run in `continuation/joint` from a full checkout. The reference implementation used Linux, Python 3.12 and CPU only. For an offline check of the published tables, run `python report.py` and `python guide_report.py`. Both use the standard library. These reconstruct counts and choices from the tables. Recomputing meshes and distances requires the steps below.

## One seed and one output

Start a fresh environment and install the four packages used to read the seed and CT. Keep the generated files outside the checkout.

```sh
W=$(mktemp -d)
python3.12 -m venv "$W/env"
. "$W/env/bin/activate"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip install numpy==2.3.5 scipy==1.17.0 tifffile==2026.12.12 imagecodecs==2026.11.11
PYTHONPATH=.. python -m unittest test_candidate test_io
python demo.py "$W/cache" "$W/example"
python grow.py "$W/example/seed.tifxyz" "$W/example/3" "$W/wide.tifxyz" --method wide
```

The example reads the CT inventory and public graph patch, resamples only the known strip, downloads 12 pinned chunks and builds a small local Zarr level. It writes `seed.tifxyz` and `grown.tifxyz` into the fresh example directory. The expected SHA-256 of the interleaved little-endian float32 XYZ array is `f54078b0755fe29081275289702da8bce1ad7902503b9b5456e855d5d9ecc1d3`. This default example, next_5500_000, is a **regression**. The old pilot had 42 errors, fixed wide 403 and joint CT 394. For a case that improved, use a different output directory.

```sh
python demo.py "$W/cache" "$W/example2" --case next_4500_029
```

The second case uses eight chunks. Expect `a7a93c8ae5c38fbd0cc0e945306d09bfe3b6f0270aae05c38fe9e630ee97cfa6`. The demo accepts IDs from the graph groups except cases requiring widened crops or refused by joint CT. It checks input hashes and the published output hash. Reuse the cache with a fresh output directory. A changed remote inventory, CT data, or numerical environment can cause a hash mismatch. The release was tested from locally cached public inputs. Fresh downloads depend on the public hosts.

## Use your own checked strip

```sh
python grow.py SEED.tifxyz LEVEL_3_DIRECTORY NEW.tifxyz --method joint
python grow.py SEED.tifxyz LEVEL_3_DIRECTORY OTHER.tifxyz --method pilot
python grow.py SEED.tifxyz LEVEL_3_DIRECTORY CHOSEN.tifxyz --guide X Y Z
```

- For **PHerc0332 scan 20251211183505 only**. Positions are XYZ at level 2 (9.596 µm per voxel). Do not open the coordinates as full-resolution voxels. The seed must have 40 rows and 40 columns, all checked and valid, with growth to the right. Each of `x.tif`, `y.tif`, `z.tif` is float32. Supply `meta.json` with `volume` equal to `"20251211183505"`, numeric `level` equal to 2, and `scale` equal to two copies of 9.596/47.46, as in the demo. Check registration before supplying metadata. The compact reader does not support arbitrary VC3D grids or implicit level conversion.
- Supply the uncompressed public uint8 level 3 directory with its original Zarr v2 metadata and nested 128³ chunks. The main CLI reads local files, checks shape and layout and refuses missing chunks. Only the demo and benchmark verify CT hashes. Use a fresh output path. The 40 by 80 mesh keeps the 40 seed columns and appends 40 predicted columns. No automatic conversion, filling gaps or merging into another surface.
- The default emits the joint fit. `--method wide` uses the fixed wide principal mode. `--method pilot` chooses a mode by predicting eight known columns. Individual modes fail on crop exits. The earlier benchmark widened two specific crops for all methods. This CLI uses the standard crop.
- In guided mode, replace X Y Z with a point you have checked along the intended sheet near the far side of the extension, in the same L2 coordinates. Distances are to the closest point on any extension triangle. The program prints the distances and selects an entire fit, without moving vertices to pass through the guide. It omits refused alternatives and requires a complete pilot. The benchmark substitutes the pilot in refused slots, which gives the same selected geometry. A guide outside the crop raises an error. A bad guide within the crop can still select a bad mesh. Check both the raw scan and any sharp folds before using the result.

## All 98 cases

Use the same environment as above. A fresh `W` is fine. No OneSheet, winding solver or GPU is needed. The benchmark uses [this scoring revision](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). Use one worker for lower memory. The CT cache alone contains 357 chunks of 2 MiB each. Allow additional space for references, the scorer and its packages.

```sh
python -m pip install pyarrow==25.0.1 Pillow==13.0.0
python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git "$W/solver"
git -C "$W/solver" checkout --detach 54435f432b755469c4214105037507f667dd18f9
python prepare.py "$W"
python replay.py predict "$W" "$W/out" --jobs 1
cmp predictions.csv "$W/out/predictions.csv"
python replay.py score "$W" "$W/out"
cmp results.csv "$W/out/results.csv"
python report.py "$W/out" --figures "$W"
python maps.py "$W" "$W/out"
for img in *.svg; do cmp "$img" "$W/out/$img" || exit 1; done
python guide_replay.py "$W" "$W/out"
cmp guides.csv "$W/out/guides.csv"
python guide_report.py "$W/out"
```

`prepare.py` rebuilds case selection using the original pinned [ATLAS and graph scripts](../fibers/coverage/rescue/external/REPLAY332.md). A previous completed replay of that study already has the five case directories, CT cache and scorer. In that case start at the prediction command with a fresh output directory. The scripts never use any PHerc. 139 contact predictions, hand fibres, ink data or unpublished labels.

## Attribution

Giorgio Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*, Vesuvius Challenge. See the [dataset and full citation](https://scrollprize.org/data#how-to-cite). PHerc. 332, scan 20251211183505. [Graph surfaces](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/) and CT remain with the original provider. The comparison figures resample, window and annotate CT and reference geometry and are offered under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). [ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K) by Qualzz20 has its [own MIT notice](../fibers/coverage/rescue/external/atlas_license.txt). Credit to Mihajlo Nestorović for RectoLocalScrollSolvers. This repository's code license does not relicense external assets.
