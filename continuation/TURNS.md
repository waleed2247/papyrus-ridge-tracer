# Does an independent unrolling place the extension on the same turn?

We compared the 28 PHerc0139 side extensions with [Andreas Hadjinicolaou’s turn meshes](https://github.com/AndreasHad04/pherc139-unrolled/tree/4474a2ef239bfb6dd4ae689ea37e5498a93306d0). The public benchmark target and each proposed surface were matched separately to this other reconstruction. Both reconstructions come from the same scan. This is a geometric check, and the physical sheet can remain uncertain even when the two assignments agree.

[All counts and distances](TURN_RESULTS.md) · [Paired records](turn_comparison.csv) · [Benchmark](BENCHMARK.md)

Of 808,000 withheld cells, the reference unrolling confidently assigned 685,218 benchmark targets. At those positions, **219,015 proposals agreed, 108,139 disagreed and 358,064 were unresolved**. Only 327,154 positions had confident assignments for both. A rate of 33.05% different among those pairs leaves more than half of the target-qualified sites unclassified.

| Extension span in grid cells | Clear targets | Same winding | Different winding | Unresolved | Same / clear targets |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 12,547 | 9,258 | 204 | 3,085 | 73.79% |
| 80 | 21,681 | 12,610 | 1,912 | 7,159 | 58.16% |
| 160 | 214,898 | 101,481 | 29,247 | 84,170 | 47.22% |
| 320 | 436,092 | 95,666 | 76,776 | 263,650 | 21.94% |

Long extensions frequently left the target winding or became unassignable. Five 320-cell cases contribute 512,000 cells. Shorter tests also differ in location, context and coverage, so this pattern does not establish a causal effect of length. Several trials reuse the same locations. These totals weight individual cells, whereas the benchmark averages case scores. They answer different questions. Inspect early and often before relying on a generated extension.

## w059 with VOLUTA 1.1

**The first distance warnings preceded the first clear winding disagreements.** In the middle eight columns, 194 of 320 proposed points exceeded the 45 µm distance limit. All 320 corresponding points on the withheld reference were within it. All three winding disagreements were in the final eight columns. These are positions along a completed fit. We have yet to test whether a live warning based on distance would help an unwrapper.

This follow-up uses just the original 1.9 mm CT extension `0139_w059__04_extend_side_k40_s40__L0`. The [VOLUTA 1.1 table](https://github.com/AndreasHad04/pherc139-unrolled/tree/5a50e3dfe3fd573639f54eb86853d7fea7a5db87#every-turn) lists w059 on both turns 58 and 59. We matched the coordinates again in each release, keeping the CT fit fixed. The 28-case table above still uses the earlier meshes.

| Columns of new growth | Reference beyond 45 µm | Proposal beyond 45 µm | Clear reference | Same | Different | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1–8 | 0 | 0 | 313 | 290 | 0 | 23 |
| 9–16 | 0 | 17 | 312 | 260 | 0 | 52 |
| 17–24 | 0 | 194 | 320 | 121 | 0 | 199 |
| 25–32 | 0 | 168 | 319 | 145 | 0 | 174 |
| 33–40 | 31 | 159 | 285 | 116 | 3 | 166 |
| **Total** | **31** | **538** | **1,549** | **932** | **3** | **614** |

The two distance columns count **all 320 positions per band** separately for each surface. The last three columns partition only positions with a clear reference assignment. Of the 614 unresolved proposals there, 520 exceeded the distance limit and 94 were ambiguous. The 51 remaining reference positions have no paired verdict. A point far from the meshes can reflect an error in the fit, a missing or displaced turn, or both. The three disagreements are grid points on one patch. They cannot tell us how many physical sheet changes occurred.

The original release gave 929 same, 4 different and 587 unresolved among 1,520 clear reference positions. Restricting both versions to the **same 1,513 clear reference positions** gives 926 / 4 / 583 for 1.0 and 917 / 3 / 593 for 1.1. One fewer disagreement comes with more uncertainty.

[Counts by band and release](voluta_w059.csv) · [Comparison code](voluta_w059.py) · [1.1 input hashes](voluta_w059_pins.json)

The 1.1 check uses turns 050–066, the VC team's hand-set centre line and the sampling, distance, runner-up and seam rules below. Neither of the two closest candidates hit the range limits. We require mark 1 at all contributing vertices. Allowing bridges and stretched regions as well (marks 1–3) gives identical counts here. The CSV includes nested subsets. Use one release, mask rule and cohort at a time.

To reproduce, use the [original CT predictions](RUN.md) and the 1.0 cache from [Reproduce](#reproduce). The first run downloads only the 1.1 centre line and 17 sets of XYZ and mark TIFFs. Add `--offline` for a populated cache and choose a fresh output path.

```sh
python voluta_w059.py "$CASES" "$PRED" "$WORK/turns" "$WORK/voluta11" "$WORK/w059-voluta.csv"
cmp voluta_w059.csv "$WORK/w059-voluta.csv"
```

## Measurement

- **Alignment.** Use all target cells `S` at identical grid indices on the withheld surface `P` and proposal `Q`. Verify the benchmark input hashes. Count any absent proposal cell (`VQ` false) as missing. Raw coordinates are XYZ in scan 20250728140407 at 9.362 µm per voxel. No registration, normal shift or fitting to the comparison mesh is applied. The turn check is evaluation only.
- **Distance.** Use turns 049–061 of the pinned release. On each complete positive-coordinate mesh quadrilateral, sample all 5 × 5 combinations of bilinear parameters 0, ¼, ½, ¾ and 1. Query the nearest sample of each turn within 28 voxels. The [author’s locator](https://github.com/AndreasHad04/pherc139-unrolled/blob/4474a2ef239bfb6dd4ae689ea37e5498a93306d0/locate.py) also uses quarter steps. Our search includes complete cells beyond the neighborhood of the nearest node and omits isolated nodes. The sampled distance approximates continuous surface distance. A 64-voxel bin filter discards only cells too far to affect this search.
- **Confidence.** Use the [source guidance](https://github.com/AndreasHad04/pherc139-unrolled/blob/4474a2ef239bfb6dd4ae689ea37e5498a93306d0/README.md) of at most 45 µm to the nearest turn and at least twice that distance to the next one. Exclusions are disjoint, in order of missing, far, boundary (nearest turn 049 or 061), doubtful, ambiguous. A sample requires mask value 90 at every vertex with nonzero interpolation weight. A doubtful nearest sample is rejected without substituting another turn. Ties are ambiguous. A runner-up beyond the search radius cannot violate the 2× criterion. Missing turns, gaps and folds can still hide a competing layer.
- **Seam.** Use the source centre line interpolated at the matched point’s Z. Add the remaining fraction of one revolution to the integer turn using the 90° seam convention in the locator. Count absolute winding difference below 0.5 as same. A difference of 0.5 or greater counts as different. This is a local test. Large displacement along the sheet can also alter winding, and errors shared across reconstructions may be invisible.
- **Spacing.** From a confidently assigned target’s matched mesh point, query the closest sample on another turn. Ignore gaps with a tied projection, an unavailable, doubtful or boundary neighbor, or a neighbor across the seam that differs by less than half a winding. This leaves 649,748 measurable gaps. The unrounded directed Euclidean separation was 12–15 voxels inclusive at 179,659 sites. Of these 62,360 agreed, 26,409 differed and 90,890 were unresolved. The interval corresponds to about 112–140 µm here. Its meaning differs from depth along Y or distance normal to a surface.
- **Distances on pairs.** On cells with two confident assignments, the benchmark target averaged 20.34 µm to its own nearest turn and the proposal 24.97 µm to its own nearest turn. A proposal close to the wrong turn can still score well on this distance. The direct mean displacement between corresponding points was 188.82 µm.

This post hoc comparison uses a limited range of an automated unrolling. The source documents incomplete papyrus coverage and known jumps. Secondary layers are omitted. Boundary exclusions flag some excursions but cannot diagnose proposals far outside this range. Ambiguous and unresolved sites deserve inspection. Agreement is neither independent human verification nor evidence of readable text.

## Reproduce

Use the environment and generated cases in [BENCHMARK.md](BENCHMARK.md). Run from the directory containing these scripts. Set `PRED` to the folder containing the 28 predictions named `<case>.npz` with arrays `Q` and `VQ`. The comparison needs the local turn cache and no CT volume. The downloader obtains only the 39 TIFFs, 13 masks and centre line in the [pinned manifest](turn_pins.json). Add `--offline` to check a populated cache.

```sh
python test_turn_check.py
python get_turns.py "$WORK/turns"
python turn_check.py "$CASES" "$WORK/turns" "$PRED" "$WORK/turn_comparison.csv"
cmp turn_comparison.csv "$WORK/turn_comparison.csv"
python turn_report.py "$WORK/turn_comparison.csv" > "$WORK/TURN_RESULTS.md"
cmp TURN_RESULTS.md "$WORK/TURN_RESULTS.md"
```

For a CSV-only audit run `python turn_report.py`. Rows named `all` and `12_15` overlap. The latter are a subset. The `given_target` columns count proposal outcomes restricted to clear targets. The distance sum columns apply only to pairs of confident assignments.

Reference meshes and doubtful masks by Andreas Hadjinicolaou. Scan, centre line and published wraps by the Vesuvius Challenge and EduceLab. The turn source credits Sean Johnson and the Vesuvius Challenge team for winding surface model v3. Source data and derived measurements are subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). No turn grids or scan data are bundled here.
