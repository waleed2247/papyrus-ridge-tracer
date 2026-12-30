# Compare a marked location on PHerc. 139

Use the original [five-winding v1.3 starting pack](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/releases/download/v1.3/PHerc0139_start_w068-w072_z00900-10700.zip). This bridge reads the same numbered points as the pack’s VC3D point collection. It leaves the meshes and both evidence layers unchanged.

[All 197 marker coordinates](results/locations.csv) · [All 197 decisions and skips](results/decisions.csv) · [Counts](results/coverage.csv) · [Ten endpoint pairs](ENDPOINTS.md)

## Replay

Set PACK to the unpacked directory containing both places_to_check files and the segments directory. From the repository or package root, run with Python 3.12, NumPy and Pillow. Write the CSVs in a new location outside the original pack.

```sh
PACK=/path/to/PHerc0139_start_w068-w072_z00900-10700
export OPENBLAS_NUM_THREADS=1
python -m continuation.patch_fill.neighbours.markers "$PACK" > locations.csv
python -m continuation.patch_fill.neighbours.markers "$PACK" --inspect-all > decisions.csv
RIDGE_START_PACK="$PACK" python -m unittest continuation.patch_fill.neighbours.test_markers
```

The commands verify hashes of both marker files and all five mesh folders. The second command also evaluates one window per eligible centre using the host triangle split. Both outputs retain the original CSV order and place identifiers. A blank measurement means unavailable. A blank locator reason means an inspection is possible. No geometry is approved by the locator.

To review a specific marker, look up its place ID, rather than its row number in the spreadsheet. For a declared tear or cut use `marker.inspect(session, tear=True)` to suppress proposals.

```python
from pathlib import Path
from continuation.patch_fill.neighbours.markers import locate
from continuation.patch_fill.neighbours.session import SiteSession

pack = Path("/path/to/PHerc0139_start_w068-w072_z00900-10700")
markers = {m.place: m for m in locate(pack)}
marker = markers[121]
if marker.eligible:
    with SiteSession(pack / "segments") as session:
        view = marker.inspect(session)
        print(marker.winding, marker.row, marker.column, view.report["decision"])
        print(view.report["reasons"])
else:
    print(marker.reasons)
```

## What is being located?

The [upstream pack](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/17ec34771d0240a442ec66f35553ed5acb1309a4/docs/start_PHerc0139.md) lists unsuffixed Z, Y, X coordinates in CSV. These must equal the VC3D point’s X, Y, Z in scan 20260102150214 at level 0, 2.399 µm per voxel. Suffixed position triplets describe other locations. Use the original winding number. The [flat grid](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/17ec34771d0240a442ec66f35553ed5acb1309a4/spiralrepair/flatten.py#L1-L10) has no direct row-to-Z conversion.

The locator takes the nearest valid native vertex in 3D within one nominal grid pitch of 20 voxels. Tied nearest vertices and remote alternatives within √3 voxels of the nearest distance block inspection. This latter tolerance accounts for a possible half-voxel rounding difference on each axis. The search fixes a review location, with no change to its coordinates. It cannot prove the sheet is correct. `distance_um` measures a marker-to-vertex offset. A lower value carries no information about repair quality.

## Coverage on the original pack

The CSV and JSON agree on all **197 place IDs**. These correspond to 191 distinct marker XYZ locations and 189 distinct nearest winding vertices. Use the first unambiguous record in pack order for each vertex.

| Stage | Places |
|---|---:|
| All markers | 197 |
| Missing an adjacent winding at w068 or w072 | 84 |
| Additional duplicate centres on w069–w071 | 4 |
| Additional incomplete 31 × 31 windows | 5 |
| Available for diagnostic inspection | 104 |

The skipped rows retain every applicable reason. There are eight duplicated vertices and seven incomplete windows overall, so adding all reasons would double-count some exclusions. Among the 104 inspected centres, nine are on w069, 22 on w070 and 73 on w071. Of these, 51 belong to the first VC3D group, 31 to the second and 22 to the third.

The 104 centres are **development examples**. They contain 31 pairs of overlapping index windows involving 42 locations. None of their target windows overlap the six previously reviewed sites in the same winding grid, but neighbouring geometry and physical CT support may overlap. No independent truth labels are inferred from the two other unrolls.

## First replay

All 104 windows returned HOLD. Every window had some boundary point without reliable two-sided support, and 103 had at least one weak point among the 432 fixed target vertices. Place 4020 was the only exception on the target rim. Even there, the neighbouring surfaces did not fully support the boundary. The whole-window rule cannot yet recommend a repair on this set.

| Warning on the original window | Windows out of 104 |
|---|---:|
| At least one unsupported boundary position | 104 |
| Some uncertainty on the original neighbouring surfaces | 104 |
| Weak fixed target rim | 103 |
| Under 30 µm clearance at the boundary | 97 |
| Under 30 µm clearance anywhere | 97 |
| Opposing gap changes on at least one column edge | 58 |
| Neighbours fail to bracket some target point | 4 |

Warnings can coincide. The 58 gap-change warnings are places to inspect in CT. They have no independent confirmation as real sheet switches. The column `original_events` counts flagged column edges, not confirmed defects. A useful next test is to ask a reviewer to mark a shorter supported span and intact endpoints, then measure whether inspection and rework take less time with the overlay. Do not relax the thresholds to convert these holds into favourable scores.

This bridge is specific to the five-winding pack. The [ordinary writer](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/17ec34771d0240a442ec66f35553ed5acb1309a4/spiralrepair/segments.py#L123-L160) does not itself generate the additional agreement layer. The host profile follows the [upstream triangle split](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/17ec34771d0240a442ec66f35553ed5acb1309a4/spiralrepair/flatten.py#L82-L98).

Mesh and marker derivatives from Abd Elilah’s spiral-fit-repair and Vesuvius Challenge contributors, G. Angelotti et al. [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Waleed, with AI-assisted development and analysis. Code under the repository MIT licence.
