# Can fibers remove false alarms from OneSheet?

**[Independent winding results are in.](TRACKS.md)** On the 39 changed fits, OneSheet referred 12/19 benchmark failures and 8/20 successes. Adding a warning for low track coverage and checking cutter retention on new growth raised that to 19/19 and 8/20 in a retrospective analysis. [Map votes using the cached tracks.](TRACKS.md#map-track-support)

**Keep the alerts.** A fiber rule removed all four false alarms while keeping all 20 benchmark failures in review on the original PHerc. 139 extensions. A length rule gave identical decisions. Small simulated changes to the dense surfaces exposed failures that the fiber rule would have dismissed. We use a [grouped review queue](review_queue.csv) that preserves every alert.

[Per-case decisions](cases.csv) · [Totals](summary.csv) · [Sensitivity](sensitivity.csv) · [Replication and external check](REPLAY.md)

## The original 28 trials

The [OneSheet v0.20.0 experiment](../../../ONESHEET.md#external-reuse-in-onesheet-v0200) combines a cutter and a check against numbered surface tracks. A stop includes a refusal or insufficient support. Wrong means a disagreement with a public reference mesh according to the [benchmark](../../../BENCHMARK.md). It does not establish which physical sheet a point belongs to.

| Rule on the 28 trials | Failures sent to review, of 20 | Good trials sent to review, of 8 |
|---|---:|---:|
| Cutter | 18 | 3 |
| Winding check | 16 | 1 |
| Winding check or weak fiber support, without cutter | 20 | 3 |
| Either OneSheet screen | 20 | 4 |
| Either screen, remove eligible short cases | 20 | 0 |
| Either screen, remove eligible cases with high seed share | 20 | 0 |
| Same fiber rule restricted to cutter-only alerts | 20 | 1 |
| Either screen, remove eligible cases with broad seed support | 20 | 3 |

An alert is eligible for removal in these experiments only if exactly one screen flags it, the cutter has not refused, every requested site has usable geometry, and published winding agreement is positive. The original 28-case table omits the vote counts. The later return adds them for the 13 control fits. Positive agreement alone cannot establish adequate track coverage. The pictured w059 case has no tracks and remains in review.

**Seed share** divides the number of sites near a chain reaching the approved starting strip by the number near any local chain. Both counts use the [six-voxel definition](../README.md#how-support-is-measured). High means a nonzero denominator and a ratio of at least one third. Weak support in the winding-only comparison includes a lower or undefined ratio, missing usable geometry or zero winding agreement. The threshold was chosen after inspecting these cases. No reference labels enter the decision function.

| Good trial originally stopped | Which screen | Reaches strip / local | Seed share | Broad support |
|---|---|---:|---:|---|
| w056 L0, 64 known columns | Cutter | 149 / 419 | 35.6% | No |
| w057 L2, 40 known columns | Winding | 280 / 490 | 57.1% | Yes |
| w058 L0, 64 known columns | Cutter | 135 / 304 | 44.4% | No |
| w058 L0, 40 known columns | Cutter | 135 / 304 | 44.4% | No |

All four were 40-column extensions. Dropping eligible alerts at that length gives the same decisions as the one-third rule on every row. All 19 longer trials failed. The last two rows share the same extension. Removing repeated geometries by retaining the narrower starting strip gives 18 failures and two false alarms among 24 cases before the override. This deduplication drops the w056 alert because its narrower-strip version passed. The review queue below deliberately keeps it.

**Broad support** asks whether at least half the transverse 8 × 8 windows contain a site supported by a chain reaching the starting strip, in every eight-column band. Only w057 L2 qualifies. Using any local trace instead would remove all four false alarms but miss two failures. See the [spatial table](spatial.csv). These are exploratory rules on previously studied sites.

## A counterexample with unchanged OneSheet inputs

We simulated changes between the sampled points of all nine short surfaces. OneSheet saw every fourth vertex along each grid axis. We checked that these samples and the entire approved band stayed byte-identical, so both recorded screen decisions still apply. We recomputed the fiber maps and dense reference scores for each variant.

The two w058 L0 rows were only five sites short of failing. A smooth displacement of about 0.25 full-scan voxels at its peak (2.34 µm) increased wrong or uncovered sites from 156 to 166 of 1,600. The cutoff is more than 160. **The cutter still flagged the patch. The one-third rule would have removed that warning.** Seed share rose from 135/304 to 156/279. This is a numerical sensitivity check on a measured surface. It does not demonstrate a physical jump.

| Across 63 simulated variants | Failures reviewed, of 12 | Good variants reviewed, of 51 |
|---|---:|---:|
| Either OneSheet screen | 11 | 24 |
| With the one-third override | 5 | 2 |
| With the broad-support override | 11 | 22 |

The six additional misses of the one-third rule are three displacements on the same w058 geometry repeated under two starting widths. Both screens already passed one failed w059 variant. These are correlated perturbations. The counts cannot estimate a real-world error rate.

[All variants and original controls](between_samples.csv) include a bilinear reconstruction inside the sampled target rectangle, leaving the last three rows and columns unchanged, and displacements along proposal normals of ±0.25, ±0.5 and ±1 full-scan voxels. The envelope is `1 − cos²(π row/4) cos²(π col/4)`. The displacement is zero at every shared sample. No reference coordinates enter the perturbations. See [the replay code](between_samples.py).

## Changing the actual CT fit

We ran four existing CT tracking settings on 13 small cases. The 13 original selections matched the earlier predictions, fiber cards, reference error masks and cutter results. The other **39 fits** include 19 failures and 20 successes. They cover 33 distinct alternate geometries at the same locations. [OneSheet returned the winding counts](TRACKS.md) for every changed fit. The following observations were made before the count, with updates from that run.

- **Cutter.** The original cutter flagged 9/19 failures and 3/20 successes on the alternatives. Counting retention only for quads with all four corners in the extension caught 10/19 with the same three false alarms. On w059 L1, 80 columns, narrow principal fit, all 238 approved quads and 17 boundary quads were retained. Only 213/306 extension quads survived. Including the starting strip raised retention from 69.6% to 83.4%, across the 80% threshold. The cutter ran on the entire surface in both tests. Only the summary changed.
- **Broad support.** Two alternate fits met this condition, both successful and both at w057 L2. None of the 19 failed alternatives met it. Both successes produced winding alerts.
- **One-third rule.** Five failed alternatives passed the cutter and had high seed share. For positive winding agreement, this rule would leave all five out of review whether the winding check passed or flagged. Against the returned counts, this rule missed nine failures overall, two more than the original two screens together.
- **A bound for one changed surface.** On w058 L2 the original 0.9911 agreement requires at least 112 vertices with votes after allowing for rounding to four decimals. At most 100 sampled vertices changed on the narrow principal fit. With the same numbered tracks, filtering window and four-voxel hit test, at least 12 hit locations must survive. This establishes positive support, without determining whether the new count meets OneSheet's 30-vote and 95% requirements. This fit failed at 15.06% wrong, passed the cutter and had 272/516 seed share. The one-third rule necessarily misses it under those conditions. The subsequent run found 95 hits among 200 sampled vertices and 97.89% agreement. The winding check passed it too.
- **Fit stability.** We also required all four fits to be valid and the largest pairwise displacement to stay within one grid pitch at 90% of target sites. The near-threshold w058 pair and the w058 L2 counterexample still passed this check. The table includes half and double pitch for sensitivity.

[All CT fits](stress_fits.csv) · [Cutter](cutter.csv) · [Retention by region](cutter_regions.csv) · [Support bounds and fit stability](alternate.csv) · [OneSheet vote calculation](https://github.com/praysimanjuntak/onesheet/blob/v0.20.0/src/winding/link_windings.py)

## What we would use now

[Group the 24 referrals into 21 review items](review_queue.csv) by identical predicted extension, final eight seed columns and validity mask. Preserve each associated case, including different approved widths. Inspect the flagged cases together. Use broad support to put one item later in the queue. Inspect that item too. This preserves all 20 original failure referrals and all four false alarms while removing three duplicate inspections of the same extension geometry. No time saving has been measured. No production thresholds have changed.

Credit to Pray Apostel for [OneSheet](https://github.com/praysimanjuntak/onesheet/tree/v0.20.0), Matt Watts for [lattice-unroll](https://github.com/mrwatts88/lattice-unroll), Mihajlo Nestorović for the [benchmark](../../../BENCHMARK.md#attribution), G. Angelotti et al. and the Vesuvius Challenge for the CT and meshes, and the [Lasagna-Fiber and registration contributors](../../FIBER_FIELD.md). Derived data are subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
