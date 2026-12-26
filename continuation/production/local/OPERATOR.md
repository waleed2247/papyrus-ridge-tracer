# Inspect a local repair on PHerc. 139

Use scan 20250728140407, level 0 XYZ in 9.362 µm voxels. The input is a registered 47.46 µm grid with a 320 × 40 checked strip on the left and a 320 × 320 extension. Exterior padding must be −1. Use the same wrapper run for both steps. A raw GrowPatch grid or another scan will not work.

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
