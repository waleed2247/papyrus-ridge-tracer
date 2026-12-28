# PHerc. 139 · Which point should we repair?

[Download the interactive viewer](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc139-Review.html) · [Abd Elilah’s five windings](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/main/docs/start_PHerc0139.md) · [Methods and credits](README.md)

Save the HTML file and open it locally. If you see source text, use Save As. The viewer opens at #655. Use the dropdown to compare #2351 at Z 30528. Green is the original grid, amber is the same grid sampled every third row and column, and pink is the Ridge estimate on that coarser grid. Toggle each line independently.

**Which location should anchor a local correction, the VC3D point or the CSV triplet labelled “ours”?** Of 100 disagreements, three sites met our exploratory geometry and boundary support checks at both choices of centre. They were #2390, #2652 and #2351. No site has been approved as a repair.

## #2351 · w069 · X 9422, Y 18001, Z 30528

All 72 sampled boundary points met the support cutoff. The centre moved 4.568 µm and the largest change was 54.024 µm, both relative to the coarse input. The contours nearly coincide around the marker. Would a wider winding view be needed to decide which path belongs here?

![CT at marker 2351 with native, coarse and Ridge contours](site2351.png)

## #655 · w068 · X 18998, Y 13938, Z 12288

Here 56 of 72 boundary points fell below the support cutoff. The pink line cuts toward dark space. We would withhold the proposal even though the geometric checks passed.

![CT at marker 655 with a visibly divergent Ridge contour](site655.png)

## All 100 red markers

We verified the red VC3D points against the CSV and used the closest valid vertex on the indicated winding. At native resolution the median grid step across complete windows was 48.206 µm. Ridge requires 130–200 µm. The tool read the five surfaces and both sidecars. Studio cannot directly export this pack or load this scan. No mesh was changed.

| Outcome | [VC3D marker](marker-audit.csv) | [CSV “ours”](red-audit.csv) |
|---|---:|---:|
| Native spacing refusal | 99 | 100 |
| Incomplete native window | 1 | 0 |
| Coarser grid passed geometry | 91 | 93 |
| Coarser grid failed spacing | 4 | 3 |
| Incomplete coarse window | 5 | 4 |
| Passed geometry and all 72 sampled boundary values ≥ 0.05 | 8 | 5 |

The last row is a subset of the geometry passes. We kept the original Ridge weights and thresholds. Every third vertex across a 31 × 31 extent gives an 11 × 11 grid with a median step of 144.503 µm at the VC3D centres. We tested a 7 × 7 redraw on that grid. The subsequent support screen uses the pack author’s 0.05 threshold. It cannot verify unsampled points or sheet identity. A red marker indicates disagreement between unrolls. It does not establish a hole or a ground-truth position.

The eight marker-centred cases were #2390, #2652, #2351, #619, #644, #645, #2963 and #321. The five “ours” cases were #2293, #2390, #2652, #2351 and #573. These are overlapping tests on the same 100 markers.

## How the seven examples were chosen

We took the first red marker in file order per winding, then added the first coarse geometry pass for w069 and w070. #121 has 35 unchecked boundary points. #1019 failed spacing. #7, #9 and #78 had incomplete sampled windows. Those four blocked cases show only input contours. Each site includes the marker plane and four adjacent views at offsets of ±10 and ±20 voxels.

[In-plane distances](local.csv) are measured from the marker XY to the nearest contour at each Z. Proximity to a marker is not a measure of accuracy. These AI-assisted exploratory tests have no independent human signoff.

Credit to TAUIL-Abd-Elilah, sheetwalk, AndreasHad04 and Giorgio Angelotti et al. for the Vesuvius Challenge scan. [Data and derived views · CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
