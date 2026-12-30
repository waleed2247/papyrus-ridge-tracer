# Where to look for two supported ends

Ten of the [104 mapped marker centres](MARKERS.md) have a candidate end on both sides for a raw CT check. **Every patch remains on HOLD.** No interior was fitted. Neighbouring surfaces can share the same error, and two individually plausible ends may belong to different sheets.

[Place 290 bookmarks](results/PHerc139-290.json) · [All ten pairs](results/PHerc139-endpoints.json) · [Coordinates and exclusions](results/spans.csv) · [CT review instructions](fieldkit/)

## Reading the coordinates

For example, at **place 290** on w071, row 307, column 1948, check columns 1944 and 1954 in the original mesh. The two supported strips include columns 1943–1944 and 1954–1955 across rows 305–309. Start from the surrounding raw scan. Follow the band from each end across several slices before deciding whether the ends can be joined. Record uncertainty if the band splits or disappears. Do not bridge a tear.

The CSV lists zero-based centre indices and native XYZ of the actual mesh vertex for each marker, followed by the indices and XYZ of the inner vertex of each selected strip on the centre row. Left means decreasing grid column and right means increasing grid column. Neither implies a direction in scanner X. Offsets are positive counts of flat grid steps. Blank fields indicate missing ends. Use the matching place ID in locations.csv for the original VC3D point, which lies near the mesh vertex but can differ by a fraction of a grid step.

## Results under the [rule recorded before the search](SPANS.md)

| Winding | Both ends for CT | Left only | Right only | Neither | Missing XYZ veto | Total |
|---|---:|---:|---:|---:|---:|---:|
| w069 | 1 | 6 | 0 | 2 | 0 | 9 |
| w070 | 2 | 6 | 2 | 12 | 0 | 22 |
| w071 | 7 | 15 | 13 | 38 | 0 | 73 |
| All | 10 | 27 | 15 | 52 | 0 | 104 |

| Place | Winding | Row | Centre column | Left | Right |
|---|---|---:|---:|---:|---:|
| 711 | w070 | 620 | 615 | 603 | 639 |
| 290 | w071 | 307 | 1948 | 1944 | 1954 |
| 501 | w071 | 451 | 1316 | 1301 | 1338 |
| 1611 | w071 | 1273 | 1999 | 1995 | 2005 |
| 4276 | w069 | 2257 | 1060 | 1031 | 1080 |
| 3837 | w070 | 2095 | 1426 | 1413 | 1450 |
| 179 | w071 | 227 | 954 | 950 | 958 |
| 15 | w071 | 87 | 1990 | 1971 | 2012 |
| 3728 | w071 | 1972 | 781 | 772 | 803 |
| 4020 | w071 | 2070 | 925 | 909 | 929 |

The original two-sided rim test found zero fully supported windows, even after increasing the square size. This endpoint diagnostic asks a narrower question. It seeks two existing strips of ten vertices each, leaving the rest of the span unverified. The ten pairs are suggestions for inspection. They do not establish a true-positive rate, saved time or restored writing area.

## Reproduce

From the package or repository root use the marker environment and original pack. The first queried example of each outcome per winding is compared with a whole-mesh query. The whole_mesh_check field marks those comparisons. All eleven matched in the initial run. A separate uncropped replay of all valid vertices across the five rows at each of the ten paired sites also reproduced all twenty endpoint positions, including the nearest offsets.

```sh
python -m continuation.patch_fill.neighbours.spans "$PACK" > spans.csv
python -m unittest continuation.patch_fill.neighbours.test_spans
```

Vesuvius Challenge, G. Angelotti et al. Mesh and marker derivatives from Abd Elilah’s spiral-fit-repair under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). AI-assisted development and analysis by Waleed. Code under the repository MIT licence.
