# Review a patch against both neighbouring turns

Papyrus Ridge can now show how a proposed patch sits between two adjacent turns. Start from a suspect vertex. Inspect how far the two surfaces are from the original row and where a redraw would move the mesh. The offline viewer gives native voxel coordinates for looking up each point in the scan.

**Use this for review only.** The prototype held all 11 selected examples. It cannot follow a sheet across a tear or certify a repair. It has no mesh writer. The earlier [reconstruction benchmark](https://github.com/waleed2247/papyrus-ridge-tracer/tree/main/continuation/patch_fill) measured a different task.

**Using spiral-fit-repair v1.3?** [Start with the marker and CT workflow](fieldkit/). It uses the host’s triangle split, supports repeated inspections and lets a reviewer return annotated coordinates. The original checks below retain their historical split for reproducibility.

## What changed on the six disputed sites?

The [earlier external review](../../../trials/PHerc139-six/) compared the original surfaces and the sampled Ridge proposals in CT. We reproduced all six sampled input and output hashes. This new check also uses two neighbouring meshes and the source pack’s per-vertex evidence. Every site had at least one weak fixed anchor.

| PHerc. 139 site | Earlier CT assessment | Weak anchors out of 72 | Weak native rim points out of 432 | New decision |
|---|---|---:|---:|---|
| 1 | Ridge preferred | 6 | 37 | Hold |
| 2 | Ridge preferred | 3 | 16 | Hold |
| 3 | Neither, torn sheet | 1 | 3 | Hold |
| 4 | Gap at the bend | 2 | 22 | Hold |
| 5 | Ridge preferred | 2 | 10 | Hold |
| 6 | Ridge preferred with drift below | 1 | 5 | Hold |

**Try site 4 first.** On row 2091, all 31 original positions have supported gaps to both neighbours. Away from this row, 22 fixed rim points fail the source evidence check. The [CT measurement at Z 40736](../../../trials/PHerc139-six/#site-4--why-the-proposal-is-on-hold) places the half-rise of a nearby band 32.3 µm from the sampled proposal contour. Close agreement between meshes cannot tell us which band belongs to the intended sheet. The measurement was made on the earlier sampled contour. The native preview interpolates additional vertices and can have a different maximum movement.

The replay uses only site coordinates and fingerprints from the archive. It keeps rejected alternatives visible for comparison. For a **known tear** like site 3, declare it in live use to suppress proposals. No CT, ink or reviewer preference enters the geometry calculation.

## Run locally

From the repository root, use Python 3.12 with NumPy and Pillow. The tested versions are below. Unzip [spiral-fit-repair v1.3, five PHerc. 139 windings](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/releases/download/v1.3/PHerc0139_start_w068-w072_z00900-10700.zip) and set `SEG` to its segments directory. Keep the original TIFFs, metadata and both evidence layers. Use a new output directory outside the source trees.

```sh
python -m pip install numpy==2.3.5 Pillow==13.0.0
export OPENBLAS_NUM_THREADS=1
SEG=/path/to/PHerc0139_start_w068-w072_z00900-10700/segments
python -m unittest discover -s continuation/patch_fill/neighbours -t .
python -m continuation.patch_fill.neighbours six "$SEG" --out local-six
python -m continuation.patch_fill.neighbours.check_start "$SEG"
```

Open `local-six/review.html` offline. Select a site and preview method, then hover, tap or use arrow keys on the grid. Grey points are fixed. Ochre points are fixed and weak. The graph always follows the original centre row. The graph omits unsupported pairs. The movement panel follows the selected native vertex. Inspect raw CT separately.

- `report.json` records the decision, measurements, reason codes and input hashes. `diagnostics.json` adds original and alternative XYZ, including rejected alternatives. Neither file is a patch to apply.
- `check_start` checks all 12 display layers against a separately loaded host target, rebuilds and reverses each layer on a copy, then tests a declared tear on site 3.
- To review one site, supply the target, turn number minus one and turn number plus one, in that order. The single-site command validates the input format and records hashes. The named replays also require the exact [source fingerprints](inputs.json). Never combine scan frames.

```sh
python -m continuation.patch_fill.neighbours one "$SEG/w071" "$SEG/w070" "$SEG/w072" --center 2091 552 --out local-bend
python -m continuation.patch_fill.neighbours one "$SEG/w071" "$SEG/w070" "$SEG/w072" --center 1707 1032 --tear --out local-tear
```

## Add a temporary layer to a host viewer

This Python adapter has been exercised on the published files. Integration inside spiral-fit-repair still needs a trial with its developer. Give it the exact v1.3 winding currently displayed. Reload after any change. A different revision needs its own compatibility check.

```python
from pathlib import Path
from continuation.patch_fill.neighbours import load_grid, review, overlay

segments = Path("/path/to/PHerc0139_start_w068-w072_z00900-10700/segments")
target, previous, following = [
    load_grid(segments / name) for name in ("w071", "w070", "w072")
]
view = review(target, previous, following, (2091, 552))
print(view.report["decision"], view.report["reasons"])
# A historical, explicitly rejected preview for visual inspection only.
layer = overlay(target, view, "ridge", diagnostic=True)
print(layer.rc.shape, layer.before.shape, layer.preview.shape)
```

`rc` contains absolute zero-based (row, column) pairs. `before` and `preview` contain detached XYZ arrays in level-0 voxels, not physical offsets. Display the two point sets as separate layers with the decision visible. Drop the layer to dismiss. The default call refuses unselected previews. Even a REDRAW requires a human CT check. No sidecar is replaced or regenerated. `view.selected_copy()` returns just a local window and leaves KEEP and HOLD unchanged.

## What the checks mean

1. The v1.3 pack uses scan `20260102150214` at 2.399 µm/voxel. Sample a 31 × 31 native window every third point. Predict the inner 7 × 7 on that 11 × 11 grid using the frozen Ridge map and a minimum-bending comparison. Interpolate absolute positions, taper the residual at the fixed rim and preserve all 432 native rim points. Require support ≥0.05 and at least one other unroll agreeing for a trusted point. Unrolls can share errors.
2. VOLUTA uses native 11 × 11 windows. Mark 1 is eligible. Other marks are protected. Missing points, locked interiors and declared cuts suppress previews. A lock is an input restriction, never evidence of finding a defect.
3. For each vertex, find the closest point on each adjacent triangulated mesh within 500 µm in scanner space. Split cells along the top-left to bottom-right diagonal. A weak nearest face, including a tie, removes support. Require opposing directions and at least 30 µm clearance. Across five central rows, flag edges when at least three rows show consistent opposing gap changes of ≥5 µm per side and ≥20 µm contrast. Count supporting rows separately. This only checks sampled positions and local joins. It cannot rule out all intersections, edge effects or shared tracking errors.
4. KEEP retains a supported, stable input. A REDRAW preview needs acceptable local shape, no flagged change of sheet, maximum movement ≤150 µm, compatible solvers and a reduction of ≥20 µm in the worst interior deviation from the two input rim medians, down to ≤25 µm. A local midpoint proposal is also considered for a spike. Otherwise HOLD. These thresholds are exploratory.

A separate [single-point mode](isolated.py) requires an independently identified isolated defect and explicit `isolated_site=True`. It checks a 3 × 3 neighbourhood and can move only the centre. Never use it as a fallback on a refused patch, tear, fold or possible sheet jump.

## What happened on the other examples?

[All 11 decisions](results/development.csv) include refusals and empty fields for unmeasured values. VOLUTA PHerc. 139 t064 showed a gap change across columns 477–478 with four supporting rows, plus another at 481–482 with three. On PHerc. 1667 t036, the warning at 191–192 had **zero** supporting rows. It cannot locate the jump reliably. Protected vertices blocked t016, t026 and t034 before measurement.

In a separate [paired test](PLAN.md), we displaced vertices on existing grids by 45 µm. Recovery required every point in the window to land within 15 µm of the unmodified mesh. Both methods were given the location. We tested the point-only method after seeing the first result and used a different grid. The rows below cannot establish which method is better.

| Development test | Eligible bands | Unaltered windows changed | Single displacement recovered | Smooth displacement recovered |
|---|---:|---:|---:|---:|
| [Full window, PHerc. 1667 t036](results/paired.csv) | 17/24 | 0/17 | 0/17 | 0/17 |
| [Isolated point, PHerc. 139 t064](results/isolated.csv) | 23/24 | 0/23 | 2/23 | 0/23 |

The full check held all 51 inputs. The ungated midpoint estimate reached the tolerance on 10 of 17 displaced points. All ten failed at least one broader check. Applying ungated Ridge would have worsened 7 of 17 point trials and 7 of 17 smooth trials. Minimum bending would have worsened 11 of 17 in each. The point-only test left 21 of 23 intact windows on hold and marked two KEEP. It also incorrectly marked three smooth disturbances KEEP. A hold leaves an existing error in place. The reference is an unverified reconstruction, and neither test measures time saved or additional legible text.

### Reproduce the VOLUTA results

Use the `turns` folders from AndreasHad04’s [PHerc. 139](https://github.com/AndreasHad04/pherc139-unrolled/tree/6e15b439022713a8629c8861170540dab69c42a0/turns) (9.362 µm, `20250728140407`) and [PHerc. 1667](https://github.com/AndreasHad04/voluta-pherc1667/tree/25daab3e67feda21d695c41b19a0a5a7d1372c49/turns) (2.399 µm, `20251217075048`). Only the folders in the manifest are needed.

```sh
A=/path/to/pherc139-unrolled/turns
B=/path/to/voluta-pherc1667/turns
python -m continuation.patch_fill.neighbours voluta "$A" "$B" --out local-voluta
python -m continuation.patch_fill.neighbours.summary local-six/report.json local-voluta/report.json > development.csv
python -m continuation.patch_fill.neighbours.paired "$B" > paired.csv
python -m continuation.patch_fill.neighbours.paired "$A" --isolated > isolated.csv
for f in development.csv paired.csv isolated.csv; do cmp "$f" "continuation/patch_fill/neighbours/results/$f"; done
```

Different numerical libraries can change hashes. Investigate a mismatch before claiming reproduction. In paired files, `initial`, `policy` and each raw method column give maximum error in µm. Blank means unavailable. An empty band had no eligible centre.

Waleed with AI-assisted development and analysis. Thanks to Abd Elilah for spiral-fit-repair and AndreasHad04 for VOLUTA. CT data credit to G. Angelotti et al., [Vesuvius Challenge](https://scrollprize.org/data#how-to-cite). [MIT code](../../../LICENSE) · [CC BY-NC 4.0 data derivatives and fitted map](https://creativecommons.org/licenses/by-nc/4.0/) · [Training, sources and credits](https://github.com/waleed2247/papyrus-ridge-tracer/tree/main/continuation/patch_fill#credit).
