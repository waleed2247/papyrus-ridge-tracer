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
