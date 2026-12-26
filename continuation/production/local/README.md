# Local repairs near the start of a long GrowPatch extension

**The same automatic edit changed three of eight 15.2 mm extensions. Each gained connected reference area.** It left the other five at their smoothed positions. The extra step fixed 2,063 sites and damaged 45 relative to smoothing. It did not rescue a full failed patch. Improvements were confined to the first 4.56 mm of growth.

[Try your own registered run](OPERATOR.md) · [Reproduce the scores](REPLAY.md) · [Generate native XY views](SPLIT_VIEW.md) · [Original method lock](https://github.com/waleed2247/papyrus-ridge-tracer/commit/4cfc12ecb47270922f04d2d5853fd2a6a05c6682) · [Additional case lock](https://github.com/waleed2247/papyrus-ridge-tracer/commit/be1d7c0825c4c1049b73bd2de3b457bb2612ddd6)

## Which GrowPatch errors did the local step repair?

The original five windows were already familiar. The [earlier split experiment](../transfer/divergence/EARLY139.md) showed the wide CT fit was sometimes closer near the seed, despite doing much worse over the full sheet. We froze the code and acceptance criteria before applying the new edit. The CT predictors and the M7-based smooth surface were already available. No reference, hand guide or case identity enters the correction function.

![Matched error maps of both edited original windows with fixed and damaged positions.](changes.svg)

On w056 L0 the repair lowered the number of bad sites, yet the continuous score fell by 0.11 versus smooth. This score also rewards closer placement *within* tolerance. On w058 L1 it fixed 1,185 sites without pushing any new site outside tolerance. That single case supplied 76% of the initial net improvement. The marked 11 × 11 neighborhoods from the earlier report went from 121 errors to 90 and from 52 to zero respectively. The native CT renderer uses actual triangle intersections through both split locations. The counts come from 3D scoring, not the appearance of the slice.

| Original five | Mean score | Errors / 512,000 | Connected mm² | Failed |
|---|---:|---:|---:|---:|
| VC3D GrowPatch | 75.534 | 73,614 | 962.960 | 3/5 |
| GrowPatch + smooth | 80.006 | 68,555 | 976.194 | 3/5 |
| Smooth + local repair | **80.248** | **67,002** | **979.747** | 3/5 |

Both [planned comparisons](PLAN.md) passed. Versus raw, 7,723 sites crossed into tolerance and 1,111 crossed out. Uncovered sites increased from 19,578 to 20,030 while covered but distant sites fell from 54,036 to 46,972. The additional local step alone corrected 1,579 and harmed 26, gaining 3.5535 mm². The first 40 growth columns accounted for 1,309 fewer errors, the next 40 for 244. None changed classification farther in. On the two-sided one-cell edit boundary, one error was fixed and none were introduced. The published benchmark's raw mean was 76.08. The paired raw result above comes from our own direct VC3D runs.

[All original scores](original/scores.csv) · [Flips and seams](original/paired.csv) · [Distance bands](original/bands.csv) · [Geometry](original/geometry.csv) · [Second numerical calculation](original/global.csv)

## Did this repeat in three further windows?

The [additional placements](NEW_CASES.md) used the same scan, original grid orientation, registered starting strip, growth length, nominal spacing for the repair and per-winding spacing for scoring. We chose valid regions with available CT coverage. The three new targets share no mesh indices with the original five on the same winding. They are related regions of one scroll. Only H triggered the repair, so the additional gain over smooth comes entirely from H.

| Three additional windows | Mean score | Errors / 307,200 | Connected mm² | Failed |
|---|---:|---:|---:|---:|
| VC3D GrowPatch | 88.700 | 17,703 | 637.390 | 0/3 |
| GrowPatch + smooth | 90.657 | 16,225 | 641.193 | 0/3 |
| Smooth + local repair | **90.820** | **15,760** | **642.309** | 0/3 |

The [same decision rule](TRANSFER.md) passed. H gained 1.1155 mm² beyond smooth. The 484 fixes came with 19 newly bad sites, including **six new errors at the boundary** and seven fixes there. Of H's 102,400 target sites, 7,250 appeared in earlier short tests. Outside that overlap, there were 307 fixes and three losses. Within it, 177 fixes and 16 losses. This breakdown was computed after the test. Keep the full 102,400 in the primary comparison. The study cannot establish performance on a new scroll or an unseen physical sheet.

[All additional scores](additional/scores.csv) · [Flips and seams](additional/paired.csv) · [Overlap check](additional/overlap.csv) · [Distance bands](additional/bands.csv) · [Geometry](additional/geometry.csv) · [Second numerical calculation](additional/global.csv)

## Every paired run

| Trial and window | Raw errors | Smooth errors | Local errors | Local fixes / losses vs smooth | Local score vs smooth | Area gain vs smooth |
|---|---:|---:|---:|---:|---:|---:|
| A · w056 L0 | 12,573 | 12,504 | 12,136 | 394 / 26 | −0.11 | +0.738 mm² |
| B · w057 L1 | 2,130 | 1,578 | 1,578 | 0 / 0 | 0 | 0 |
| C · w057 L0 | 6,160 | 4,388 | 4,388 | 0 / 0 | 0 | 0 |
| D · w058 L0 | 15,550 | 13,629 | 13,629 | 0 / 0 | 0 | 0 |
| E · w058 L1 | 37,201 | 36,456 | 35,271 | 1,185 / 0 | +1.32 | +2.816 mm² |
| F · w056 | 2,908 | 2,293 | 2,293 | 0 / 0 | 0 | 0 |
| G · w058 | 4,691 | 4,439 | 4,439 | 0 / 0 | 0 | 0 |
| H · w059 | 10,104 | 9,493 | 9,028 | 484 / 19 | +0.49 | +1.115 mm² |

## What the tool does

1. Use the [registered VC3D result](../README.md) and the existing M7 correction. Run wide CT and 3D transport forward from the same approved strip. They use the same CT and can miss the same contact.
2. Compare the smoothed surface with both predictions along the local CT normal. Require agreement between the two CT forecasts within 0.30 nominal sheets and a consistent half-sheet disagreement with the smooth surface across a local majority. Only splits near the beginning can initiate a repair.
3. Follow that disagreement while it stays connected and on the same side. Fade the displacement into the surrounding grid. Retain the checked strip and all vertices after 96 growth columns. No forecast is filled in where a tracer has stopped.
4. Reduce displacement near folds, triangle reversals or excessive stretch. Return the original smooth result if this fails. On these eight surfaces there were no new folds, degeneracies, reversals or principal stretches outside 0.5–2. The largest observed edit was 17.81 voxels. Check the surface before accepting it. These checks cannot exclude distant self-intersections or detect both tracers following the same wrong sheet.

**Scoring.** Every 320 × 320 growth grid counts in full. An error is an uncovered reference site or a normal error at least half the benchmark sheet spacing. More than 10% errors fails the window. Connected area sums physical reference quads with four passing corners connected by edges back to the first growth column. The second calculation uses a global closest-triangle search. Neither calculation is independent human validation. Summed agreement with a mesh does not establish unique papyrus recovered, legibility, physical sheet identity or operator time saved.

**Credits.** Giorgio Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite), PHerc. 139 / ESRF scan 20250728140407. [VC3D](https://github.com/ScrollPrize/villa/tree/e5707e413e61fc3e67af6b98ea5bd713fe0110d1) and M7 by the Vesuvius Challenge contributors. Benchmark, placement and evaluation by [Mihajlo Nestorović](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). Thanks to AndreasHad for suggesting inspection at tracer splits. Papyrus Ridge code developed with OpenAI Codex under [MIT](../../../LICENSE). Original data terms apply, including [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for derived scan views.
