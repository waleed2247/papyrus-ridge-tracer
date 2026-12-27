# Frozen CT alignment trial · aggregate results

**Reviewers should finish and export their observations before reading this page.** The assignment key and individual results are private.

## Decision

Keep the original Ridge workflow as the default. The CT correction reduced the number of samples in dark space on both scrolls. The visible surface still needs checking. The guarded policy lost two mesh passes across the 96 sites. The boundary check identified a group with more errors on each scroll, but withheld 29 of 48 proposals on PHerc. 1667. **The full technical target was missed.** Human assessment is pending.

The [method, draw and decision rules](https://github.com/waleed2247/papyrus-ridge-tracer/commit/1be4c49b6e82cf531504047b0ee394cf26613ac8) preceded prediction. The [prediction and warning receipt](https://github.com/waleed2247/papyrus-ridge-tracer/commit/a48d31e8e0a9d591ba7fe276ed72a5cb59d3b916) preceded scoring. Thresholds were left unchanged. See [machine-readable results](scores.json) for every prespecified comparison.

## What changed on the same 96 regions?

All comparisons start with the original unassisted Ridge fill. For the guarded comparison only, a refusal retains that prediction in the score. An operator receives no candidate on a refusal. The raw comparison applies the correction at every site, including withheld sites. The offered comparison describes only the subset that passed the checks. Never compare across those denominators.

A mesh pass requires **all 49 hidden vertices** to be within 38 µm of their corresponding public coordinates. The maximum is taken within a tile before summarizing across tiles. Gains and losses count crossings of that threshold. Lower is better for error and dark counts.

| Scroll and comparison | Sites | Mesh passes before → after | Gained / lost | Median maximum XYZ error, µm | 95th percentile, µm | Median maximum normal error, µm | Dark CT samples |
|---|---:|---:|---:|---:|---:|---:|---:|
| Paris 4 · guarded | 48 | 34 → 31 | 2 / 5 | 32.80 → 31.28 | 58.90 → 61.02 | 32.77 → 31.20 | 1,431 → 1,300 |
| 1667 · guarded | 48 | 20 → 21 | 1 / 0 | 48.56 → 47.42 | 132.80 → 132.80 | 33.63 → 33.63 | 3,149 → 3,056 |
| Paris 4 · raw | 48 | 34 → 32 | 3 / 5 | 32.80 → 31.28 | 58.90 → 61.36 | 32.77 → 31.20 | 1,431 → 1,280 |
| 1667 · raw | 48 | 20 → 21 | 1 / 0 | 48.56 → 46.71 | 132.80 → 131.88 | 33.63 → 30.83 | 3,149 → 2,977 |
| Paris 4 · offered | 44 | 33 → 30 | 2 / 5 | 30.71 → 30.12 | 52.53 → 54.43 | 30.65 → 30.01 | 1,248 → 1,117 |
| 1667 · offered | 19 | 12 → 13 | 1 / 0 | 27.41 → 30.05 | 75.00 → 75.43 | 26.96 → 28.85 | 889 → 796 |

The policy moved the maximum closer on 32 tiles, farther on 31 and left 33 unchanged. Neither method produced a nonpositive triangle against the reference. There were zero new tiles above 100 µm. All four existing extreme errors on 1667 remain in the guarded score. Paris met the geometric tolerance exactly at the allowed loss of three passes. A tolerance permits some degradation.

The guarded dark count fell from 4,580 to 4,356 across 12,288 triangle centroids. These points differ from the target vertices but share the CT signal used to fit the correction. A different face or neighbouring sheet can be bright. The 128 samples per tile are correlated. They do not give 12,288 independent tests.

## Can the rim warn a reviewer?

The target is an error of the **original Ridge fill** against the public mesh. A warning can identify an uncertain location even if the subsequent adjustment would help. Even when the check is quiet, the operator still needs to verify the sheet and face.

| Scroll | Failures in warned tiles | Failures in unwarned tiles | False alarms | Missed failures | Offered | ≥50% offered |
|---|---:|---:|---:|---:|---:|---|
| Paris 4 | 3/4 (75%) | 11/44 (25%) | 1 | 11 | 44/48 | Yes |
| 1667 | 21/29 (72%) | 7/19 (37%) | 8 | 7 | 19/48 | No |

The warning concentrated errors on both scrolls, but missed 18 of the 42 original failures. Paris only had four warnings. On 1667 the inner-ring gap test fired 22 times, sparse support 19, bending 12 and low contrast 4. These categories overlap. The two sites failing the separate geometry checks already had rim warnings. Increasing coverage by relaxing the check now would require another prospective test.

## Integrity and limitations

- The draw excluded old training and test vertices by more than 1 mm. Both scrolls had been studied before. We used one GP mesh in Paris and a new crop of the same 1667 mesh. These are intact public surfaces with coordinates withheld. The experiment cannot measure real defect prevalence.
- The initial 1667 read stopped at a missing object. Before scoring we added a cache reader to apply the scan's documented zero fill only after verifying the metadata, exact missing key and storage listing. No sites changed. Twelve omitted blocks occurred in the prediction cache. A later audit counted 5 tiles whose interpolation neighbourhoods touched a sparse block. All 5 were withheld. Sparse blocks touched 22,998 samples used in prediction. At scoring time they touched 137 centroid samples on each surface. Masked pixels inside present blocks may also be zero. We kept every score.
- All 96 pairs and diagnostics replayed exactly with NaNs in place of masked coordinates. All 6,912 observed rim positions were unchanged. The largest measured displacement after storing float32 coordinates was 20.001 µm. A separate calculation verified all per-scroll paired counts.
- The internal review tests visible band continuity on multiple slices. It cannot by itself establish a correct writing face, reveal ink, measure labour saved or establish performance on another scroll. A repair-time claim would require timing complete real repairs, including inspections and rejected attempts.
