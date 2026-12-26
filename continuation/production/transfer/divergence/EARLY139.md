# What did the two tracers disagree about on PHerc. 139?

On the five [15.2 mm extensions](../../README.md) both surfaces started from the same checked strip. When the two predictions separated, **GrowPatch was better in two neighborhoods, wide CT was better in two and both passed in one.** A split is useful for inspection. The gap alone cannot tell a reader which surface to accept.

![Five matched patches around the first split with varying error counts in wide CT, GrowPatch and refined GrowPatch.](early139.svg)

Every square shows the same 121 growth positions as its neighbors on that row. The reference test counts both uncovered and distant positions. The wide CT fit is a poor overall tracer on long extensions, failing on all five. Even so, at w056 L0 it passed every position in the highlighted square. Both GrowPatch variants failed all 121. At w057 L0, wide CT failed 84 and GrowPatch passed all 121. At w058 L0 both passed the entire neighborhood even though the full GrowPatch surface failed. These are disagreements with public meshes. This test did not use hand fibers or change a single vertex.

## What was selected?

This is a retrospective diagnostic. We had seen the long-run errors. We first tried the [locator](LOCATE.md) on the full registered fits. With wide CT the locator accepted only C and E. The CT growth on A, B and D contained missing vertices. Changing to the larger transport crop still left two incomplete fits and one reversed grid line. We preserved all [full-grid checks](early139.csv).

We therefore checked a common, complete early region on **every** window, all 320 rows by the first 40 growth columns (about 1.9 mm beyond the seam). The point comes from wide CT versus raw GrowPatch. The detector uses the median absolute gap over an 11 × 11 block along CT normals and selects the first column where it reaches half the benchmark spacing. The earliest possible center is five vertices into growth, measured from index zero. On A and E the first eligible block already crosses. The physical onset may come earlier.

We used the spacing recorded per winding in the original 139 benchmark. An initial diagnostic using one shared spacing gave different locations, especially for B and C. The figure uses the per-winding values. It shows the same CT method used in the [332 test](README.md). [All 15 rows](local139.csv) include the two transport variants, which support the same local ranking on all five windows. These fits share data. Counting them as 15 independent trials would overstate the evidence.

The columns ending in `_center` flag an error at the selected position, `_bad` counts errors in its neighborhood and `_mean` gives the mean neighborhood count over all 310 eligible center rows at the same growth column. For w056, GrowPatch averaged 14.72 errors at this column versus 121 at the split. For w058 L1 it averaged 3.09 versus 45. This small diagnostic does not measure sensitivity or false alarm rates on unseen patches.

## Reproduce

From this folder, check all 15 rows against the published categorical maps and render the figure with NumPy and Pillow.

```sh
python prefix139.py
python plot139.py /tmp/check-early139.svg
cmp early139.svg /tmp/check-early139.svg
```

To check the locations, set W139 to a rebuilt [PHerc. 139 workspace](../../REPLAY.md) containing all five GrowPatch runs and all CT fits. The script checks prediction hashes against the published tables. It then computes the locations before opening the error maps.

```sh
python prefix139.py --work "$W139" --out "$W139/splits"
diff -u early139.csv "$W139/splits/early139.csv"
diff -u local139.csv "$W139/splits/local139.csv"
```

[Source credit and data terms](../../README.md#credits) · [MIT code](../../../../LICENSE)
