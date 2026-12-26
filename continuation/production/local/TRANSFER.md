# Three additional extensions on the same scan

This protocol follows the [locked repair](https://github.com/waleed2247/papyrus-ridge-tracer/commit/4cfc12ecb47270922f04d2d5853fd2a6a05c6682). Its original run has been launched. The additional origins were identified from coverage and mesh inventory, without computing results here. Use exactly the following original-orientation padded frame origins, zero-based in upstream benchmark grid coordinates. Do not substitute easier cases.

| Winding | Row | Column |
|---|---:|---:|
| w056 | 347 | 1013 |
| w058 | 893 | 1044 |
| w059 | 903 | 966 |

Use the original upstream 424 × 424 side layout with 320 rows, a 40-column checked band and a 320-column target. Verify valid geometry, the actual degree of overlap with the five long cases and overlap with other smaller benchmark tasks. These are additional placements on previously studied surfaces. Selection depends on cache coverage and reference geometry, not on random sampling. These are not independent scrolls, leaderboard cases or physical labels.

Rebuild a registered, one-thread VC3D GrowPatch run using the same pinned solver and predictions, RNG seed zero and no grid expansion. Use the established smooth, wide CT and 3D transport settings. Apply the original locked proposal unchanged to these new fits, no guides or additional adjustments. Report all three arms separately from the five benchmark runs, all targets and the same [decision criteria](PLAN.md). If a CT forecast is incomplete retain its missing vertices as missing. A refused proposal retains smooth. If no valid baseline or required input is available, report it explicitly and do not claim a complete transfer test. No change to cases for poor outcomes. All measured gains are reference agreement.
