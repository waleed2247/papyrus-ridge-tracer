# PHerc. 1667 · Four Ridge redraws for CT overlays

**All four are on hold for review.** These are the original no-guide proposals. A local redraw cannot restore sheet continuity if the same error continues through its fixed boundary.

[Combined point table](points.csv) · [Raw CSV](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc1667/voluta/points.csv)

Scan `20251217075048` · **X Y Z in native level-0 voxels** · 2.399 µm per voxel. Use coordinates directly. Mesh rows and columns are zero-based. Each headerless XYZ file has the 49 proposed interior points, ordered by increasing row, then column.

| Turn and points | Centre (row, column) | Redrawn rows | Redrawn columns | Reference CT plane Z |
|---|---|---|---|---:|
| [t016.xyz](t016.xyz) | 271, 158 | 268–274 | 155–161 | 16154 |
| [t026.xyz](t026.xyz) | 439, 182 | 436–442 | 179–185 | 26890 |
| [t034.xyz](t034.xyz) | 477, 106 | 474–480 | 103–109 | 33850 |
| [t036.xyz](t036.xyz) | 304, 190 | 301–307 | 187–193 | 25122 |

For contours, group the CSV by `turn` and reshape each group to 11 × 11 in file order. **`proposal_x,proposal_y,proposal_z` are Ridge.** The original VOLUTA coordinates are `x,y,z`. Each grid includes the 49 interior vertices and 72 unchanged rim vertices. The `mark` column preserves the original flag.

To draw a native XY section, split each cell along the diagonal from (row, column) to (row + 1, column + 1) and intersect both triangles with the chosen Z plane. Filtering vertices by rounded Z misses every proposed interior point on the four reference planes.

Source grids and [reference locations](https://github.com/AndreasHad04/voluta-pherc1667/blob/25daab3e67feda21d695c41b19a0a5a7d1372c49/by_lot.csv) by [AndreasHad04](https://github.com/AndreasHad04/voluta-pherc1667/tree/25daab3e67feda21d695c41b19a0a5a7d1372c49). Scan credit to G. Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite). Window extracts and [Ridge proposals](https://github.com/waleed2247/papyrus-ridge-tracer/tree/d33747fe8f091a06b37222a06c27450f719bcb1b/continuation/patch_fill) by Waleed, with AI assistance. Data under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
