# Short starting paths for fiber review

When an annotator wants a short starting point, we can scan different parts of the same predicted fiber. On the 15 public cubes outside development, the number of strict matches among up to 50 suggestions per cube rose from **227 to 335 of 735**. It rose on each of the 15 cubes. At ten suggestions the count rose from 66 to 76 of 150, with nine cubes improving, three tying and three worsening.

**The cost is length.** At the larger budget, mean endpoint span fell from 116.0 to 52.8 voxels. Summing the endpoint spans of the strict hits gave 21,592 voxels for the original queue and 17,680 for this scan. A span measures the distance between endpoints. Summed spans can overlap and do not measure unique fiber length. Use the [original queue](PRIORITY.md) for longer paths. The short windows improve the number of starting points agreeing with annotations. Neither approach has demonstrated a reading gain, a correct winding assignment or a reduction in human review time.

## Results

Each cell compares the original CT-ranked and refined queue → the window scan after refinement. The same [strict and wider tests](PRIORITY.md) require both endpoints and at least 90% of samples to agree with one uniquely nearest annotation, within two or four voxels respectively. Held-out refers to the upstream mask model's training split.

| Group | First ten, strict | First ten, wider | Up to fifty, strict | Up to fifty, wider |
|---|---:|---:|---:|---:|
| S1 development 256³ | 7 → 11 / 30 | 24 → 29 / 30 | 13 → 48 / 150 | 91 → 120 / 150 |
| S5 development 256³ | 4 → 12 / 30 | 23 → 28 / 30 | 12 → 35 / 150 | 84 → 114 / 150 |
| S1 follow-up 256³ | 0 → 5 / 20 | 12 → 17 / 20 | 4 → 28 / 100 | 48 → 77 / 100 |
| S3 held-out 512³ | 58 → 61 / 80 | 74 → 76 / 80 | 203 → 265 / 400 | 332 → 362 / 400 |
| S5 held-out 256³ | 4 → 7 / 20 | 9 → 13 / 20 | 7 → 15 / 85 | 22 → 34 / 85 |
| S5 cross-scroll 512³ | 4 → 3 / 30 | 20 → 22 / 30 | 13 → 27 / 150 | 105 → 119 / 150 |

On S5 held-out, all 41 and 44 eligible predicted IDs are already included at the larger budget. The gain there comes from choosing a different part of an existing ID. Their strict-hit span sum increased from 449 to 791 voxels. On S5 cross-scroll the top ten deteriorated and the strict-hit span sum at fifty fell from 1,668 to 1,425. [See the input and annotation diagnostics](SCROLL5.md).

## Fixed scan

1. Retain every eligible complete Ridge v2.1 path. Walk each original polyline in its stored order. At arc distances of 0, 16, 32, … voxels, take the first control point at or beyond that distance as a potential start. Stop at the first subsequent control point giving a straight-line span of at least 50 voxels. Add an analogous window anchored at the final point. Use at least three points and remove duplicate ranges.
2. Apply the existing mask and CT [profile ranker](profile_rank.py) to each contiguous range. Keep the highest scoring range per predicted ID. Ties prefer a whole path, then lower seed ID, start and stop index. Original paths and windows from the same label compete. Longer paths have more opportunities to score well.
3. Apply [combined recentering](CENTERS.md) to each selected range. If the proposed span would drop below 50, keep both original endpoint positions. This happened five times among the 735 non-development suggestions. Integer and refined spans both meet the minimum. Unedited integer windows alone gave 324 strict hits, compared with 335 after refinement.

The 13,948 eligible complete paths outside development became 85,169 candidates across the same 10,605 distinct per-cube IDs. The scan chose a proper subrange in 721 of 735 cases. Only 327 of the original selected IDs survived at the larger budget. It changes both which paths to inspect and where on each path to start.

## Does choosing a particular window help?

The following are paired strict counts at the larger budget. Each comparison uses only matched pairs. The second count in a cell is the control.

| Group | Scan vs unused label | Scan vs other window of same parent |
|---|---:|---:|
| S1 follow-up | 28 vs 14 / 100 | 28 vs 28 / 100 |
| S3 held-out | 265 vs 116 / 400 | 262 vs 223 / 396 |
| S5 held-out | No unused labels | 15 vs 13 / 73 |
| S5 cross-scroll | 27 vs 19 / 150 | 27 vs 31 / 149 |
| Combined outside development | **320 vs 149 / 650** | **332 vs 295 / 718** |

For the first control, assign one unused ID to each selected range where possible. Maximize pair count, then minimize total relative span error within a 10% limit. The second control takes the closest-span alternative range of the same original seed within 10%, preferring a more distant midpoint in node indices on ties. Ranges can overlap. All controls use the same refinement and endpoint guard. Matching uses no annotations. At ten suggestions the corresponding counts were 76 vs 40 of 150 and 76 vs 73 of 149. These comparisons provide weaker support for choosing a specific position on a given path than for selecting a promising fiber. In particular, the same-parent control did better on S5 cross-scroll.

The [per-cube CSV](../scores/windows.csv) contains both budgets, counts, span sums and controls. Span columns use the unmodified integer endpoint distance unless marked `actual`. A `_hit_span` field sums it only over passes. The final columns give discordant paired counts at two voxels. The two budgets overlap and paths within cubes are dependent.

## Exposure and reproduction

Existing results on all public cubes and the [diagnostic audit](SCROLL5.md) motivated this experiment. It is exploratory. We used the existing coefficients trained on the six development cubes and checked window behavior on those six. We fixed the scan and controls locally before evaluating the new selections on the other 15. The [source hashes](../scores/window_freeze.sha256) identify the files used here. They are a local record, without independent timestamping or blinded validation.

Use the [pinned environment](../REPRODUCE.md) and [registered images](../CT_DATA.md). Set `GT`, `CT` and `NML` to absolute paths for ScrollGT with data, the verified TIFF directory and the [complete, unmodified NML cache](CENTERS.md). Run from the repository root. To produce one verified full source NML if needed, use a fresh location and the matching Ridge prediction.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$GT/src"
cube=s5_13497_01497_02497_256
work=$(mktemp -d)
target="$GT/data/fibers_$cube"
mkdir "$work/source"
python portable/ridge2/trace_v2.py "$target/mask.npz" "$work/ridge"
python review/to_nml.py "$target" "$work/ridge" "$work/source/$cube.nml" --dataset local-frame-check
python review/scan_windows.py "$GT" "$CT" "$work/source" "$cube" "$work/windows" --count 50
```

The predictor checks the mask, metadata, full source NML and CT. It reads no manual skeletons. The output `windows.nml` contains only selected original nodes and edges in their original frame. The `windows.json` sidecar stores zero-based, half-open node ranges, IDs, scores and proposed fractional cube-local ZYX coordinates. The pinned NML dataset name is a placeholder. Confirm registration before use. To validate the scan against annotations, use the complete 21-cube cache.

```sh
sha256sum -c scores/window_freeze.sha256
(cd review && python -B -m unittest test_windows -q)
python review/benchmark_windows.py "$GT" "$CT" "$NML" "$work/windows.csv" all
diff -u scores/windows.csv "$work/windows.csv"
```
