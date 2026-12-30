# PHerc. 139 · Six disputed patches

Abd Elilah, the developer of [spiral-fit-repair](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair), selected six small sites and compared the original meshes and Ridge proposals against the scan. **He clearly preferred Ridge at three sites.** Two other proposals had local problems, and a torn sheet needed a redraw. The table includes the follow-up at site 4.

| Site | Winding | Row, column | External CT review | Ridge decision |
|---|---|---|---|---|
| 1 | w070 | 876, 1329 | Original jumps off the sheet. Ridge preferred. | Keep as candidate |
| 2 | w071 | 1992, 1761 | Original jumps off the sheet. Ridge preferred. | Keep as candidate |
| 3 | w071 | 1707, 1032 | Neither trace resolves the tear. | Redraw |
| 4 | w071 | 2091, 552 | Tentative preference for Ridge. Closer inspection places the line in a gap at the bend. | Hold |
| 5 | w071 | 1944, 1908 | Original jumps off the sheet. Ridge preferred. | Keep as candidate |
| 6 | w071 | 525, 933 | Ridge preferred overall. The lower half drifts beside the sheet. | Refine |

This was a selected, unblinded review. Abd Elilah used Claude Code to help inspect the scan. Waleed used Codex for implementation and analysis. The developer agreed to report all six outcomes, including failures and AI assistance. The preferences do not establish physical sheet identity, a success rate, time saved or extra letters read. No edits were applied to the original meshes. Integration remains untested in the developer’s workflow.

## Site 4 · Why the proposal is on hold

The reviewer estimated a gap of roughly 30 µm on slice 40,736. We then measured the intensity rise toward the band he indicated. Halfway up that rise, the distance was **32.3 µm**. The band could have split from a neighbouring sheet. A fixed offset across the bend would ignore the changing distance and uncertain sheet identity.

![CT profiles show a half rise at 41.2, 32.3 and 25.2 µm on three successive sampled planes.](site4.svg)

| Native Z | 25% rise | 50% rise | 75% rise |
|---|---:|---:|---:|
| 40,728 | 38.3 µm | 41.2 µm | 44.3 µm |
| 40,736 | 28.0 µm | 32.3 µm | 35.9 µm |
| 40,744 | 21.7 µm | 25.2 µm | 29.1 µm |

Thresholds show sensitivity to the definition of the edge. The three nearby planes sample one bend. These are exploratory distances in the XY plane, with no claim of subvoxel accuracy or an independent replication.

### Replay the measurement

Run from the repository root with Python 3.10 or newer. Only the standard library is needed.

```sh
python3 trials/PHerc139-six/replay.py
python3 trials/PHerc139-six/replay.py --svg check-site4.svg
```

[Site 4 inputs](site4.json) contain three 36 × 40 scalar CT crops, their native XY origin, the saved proposal contour segments relative to each frame centre, and SHA-256 hashes of row-major 8-bit pixels. The original 397 × 397 frame hashes are provided for cross-checking. The replay verifies the cropped pixels and recomputes the table from them. It starts at the archived contour and does not regenerate a mesh.

On each slice, project native (X, Y) = (11340, 7555) to the nearest segment of the Ridge contour. Sample perpendicular to it toward decreasing X and Y over 25 voxels in 0.1-voxel steps. Average five bilinear profiles offset tangentially by −2 through +2 voxels. Find the lowest intensity before the maximum, then linearly interpolate each threshold’s first crossing on that rise. The site and direction were known before this measurement.

## Original geometry and provenance

- [Six-site data and proposal fingerprints](outcomes.csv) use zero-based native grid indices. Movement measures displacement from the input. The true position remains unknown. Each mesh hash covers an 11 × 11 × 3 array of little-endian float32 XYZ values in row-major order.
- [Source pack v1.3](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/releases/download/v1.3/PHerc0139_start_w068-w072_z00900-10700.zip) by Abd Elilah. Scan `20260102150214`, level 0, 2.399 µm per voxel. Archive SHA-256 `f8fe659ad2dcb3873803e74998a1c1fa9a7d96d129c513a8bd6b1a8c922ac953`.
- [Original Ridge code](https://github.com/waleed2247/papyrus-ridge-tracer/tree/6e25cc77205091c5645344b630858f6522cdaa9a/continuation/patch_fill). Each sample takes every third row and column in a centred 31 × 31 native window. Ridge predicted all 49 interior points from 72 fixed boundary points without a guide, CT or neighbouring turns. The archived review contours split cells from top right to bottom left. The new neighbour-aware prototype was not used for these six proposals.
- CT credit to Giorgio Angelotti et al., [Vesuvius Challenge and contributing segmenters](https://scrollprize.org/data#how-to-cite). CT and mesh derivatives and chart under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Replay code under [MIT](../../LICENSE).
