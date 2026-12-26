# Inspect a local repair on PHerc. 139

Use scan 20250728140407 in level 0 XYZ (9.362 µm voxels). This tool accepts a 47.46 µm registered grid with 320 rows, a checked strip of 40 columns on the left and 320 growth columns. The exterior is padded with −1. It expects the [RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9) wrapper output. Confirm registration and scan identity yourself if metadata is missing. Raw GrowPatch solver grids need registration first.

## One command with a cache

From this directory in Python 3.12, set RUN to the folder containing `surface/`, `known.png` and `area.png`. Keep `report.json` if available. Supply separate output and cache paths. The output path must be new.

```sh
python -m pip install -r ../requirements.txt
python try_run.py "$RUN" ./review ./cache --download
```

This computes the M7 correction and then the two CT forecasts and local edit. It requests public chunks by their indices, so the server can see roughly which parts of the scroll you use. It never uploads the mesh or masks. For the tested strips budget several hundred MB for the cache. The helper fetches only needed M7 and level 2 CT chunks. It checks available CT hashes and lists any previously unpinned CT keys in `new-ct-keys.json`. M7 hashes are recorded on first use. Omit `--download` to require a populated cache. No GPU, reference or leaderboard is required.

Compare the original with `review/smooth/surface.tifxyz` and `review/candidate/surface.tifxyz` in CT. Inspect `review/candidate/shift_vox.tif` for edit locations and `review/candidate/audit.json` for the decision. Treat any exception as an incomplete run. The original is never overwritten. Please report the scan, whether the candidate was useful, regions you reverted and any time spent correcting it. A refusal or a harmful edit is useful evidence too.

## Existing offline files

Run from this directory in a Python 3.12 environment with [the operator dependencies](../requirements.txt). Use existing local files. Nothing is downloaded or submitted.

* RUN contains the registered GrowPatch `surface/`, `known.png` and `area.png`. Keep `report.json` with them if available.
* SMOOTH contains `surface.tifxyz/` and `audit.json` from [apply.py](../apply.py).
* CT points to the flat CT cache used by the [PHerc. 139 replay](../REPLAY.md), with raw level 2 uint8 chunks named `2_z_y_x`. Use the CT cache, separate from the M7 prediction store.
* OUT must be a new directory outside the inputs. Its parent must already exist.

If needed, first produce SMOOTH in a fresh directory with a local M7 level.

```sh
python ../apply.py "$RUN" "$SMOOTH" --scan 139 --level "$M7/0"
```

For the five original benchmark windows, run the repair with the published CT hashes.

```sh
python export.py "$SMOOTH" "$RUN" "$CT" "$OUT" --pins ../../chunks.json
```

For other windows use a matching CT hash manifest, one SHA-256 value per flat chunk filename. Without `--pins`, the tool records hashes of the local bytes and checks them again during loading. This cannot verify their source. Confirm the scan and cache before running.

Open `shift_vox.tif` to find changes relative to SMOOTH. It uses the input grid including padding. Brightness values are displacement magnitudes in voxels. Inspect `surface.tifxyz/` alongside both previous surfaces in CT, especially near the starting strip, large shifts and the transition back to the original growth. The proposal can move vertices by about 26 voxels. No vertex beyond the first 96 growth columns is changed.

A complete output has an `audit.json` written after readback. It contains hashes, CT support, vote and geometry statistics. Status `review` means a candidate changed. Status `unchanged` means no vertices moved. Status `refused` means the geometric guard could not accept an edit. A geometric pass cannot verify sheet identity or exclude distant self-intersections. The program never accepts a correction on your behalf.
