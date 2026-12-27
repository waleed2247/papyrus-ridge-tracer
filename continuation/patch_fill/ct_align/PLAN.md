# CT alignment and rim check · 27 December 2026

This protocol is frozen before applying the two methods to the new locations. Development used existing public trials, including the first twelve internal review locations. No personal responses are included. We inspected the shapes, availability, spatial separations and counts of candidate grids before the freeze. This is a spatial transfer test on previously studied scrolls, not an unseen-scroll claim.

## What goes in

Use the [previous locked arrays](../lock.json) and original meshes. A single GP mesh, Paris 4 segment 20231012184424, avoids counting multiple Paris annotations of a location. We allow eligible parts of that mesh which the earlier cross-GP filter discarded. For PHerc. 1667 use rows [128,500), columns [4500,6000) on the same native t2 mesh. These populations are different from the original benchmark. There is no comparison across populations.

On each scroll, draw 48 complete 11 × 11 tiles with origin residue zero within the specified crop. No vertex within 1 mm of any training or test vertex from that scroll in the prior locked experiment. Require the new inner-ring mean to be more than 5 mm from the centres of the previous illustrated and review examples and more than 2.7 mm from other new inner-ring means. Use the deterministic hash order in draw_new.py. The spatial exclusion uses positions for selection only. Remove the central 7 × 7 XYZ before prediction. Original coordinates are never CT targets. The previously supplied methods, maps and CT sampling conventions are pinned at commit 73276669f82abb5b5113684f1b28f5f1560c681d.

## Method

Run the published unguided Ridge map as the control. Use local CT profiles on its normals from −144 to +144 µm, averaging the point and four 36 µm tangential neighbours. Scale using the known rings, smooth in depth, estimate short-range displacements with a distance penalty and subtract part of the median rim offset. Apply a spatially regularized update of at most 20 µm per interior vertex. Keep all 72 rim vertices exact. The two supported CT scans are 7.91 and 9.596 µm per sampled voxel. There is no use of the human clicks as exact guide vertices.

Warn if the ring CT contrast range is below 30, at least 12 of 72 ring locations have weak local CT support, at least three consecutive inner-ring vertices are weak or the 90th percentile of the rim second-difference norm exceeds 50 µm. A weak vertex has smoothed normalized support below 0.28 throughout ±24 µm. The separate pre-existing geometric checks apply to both surfaces. A warning or geometry failure withholds an operator edit. Keep raw predictions including warnings for research. CT intensity and curvature are clues, not evidence of physical identity.

## Scoring and decisions

Lock both predictions and diagnostics before scoring. Report raw aligned vs unchanged over all 96 and the guarded policy which retains the original on a refusal. Always include rejected cases. Also report supported cases separately. All comparisons use the same tiles. No retuning after scoring.

- Report the original all-49 within 38 µm test, paired gains and losses, median worst XYZ error, normal displacement, tails over 100 µm, orientation reversals and coverage. Geometric guard for the policy on each scroll: lose at most 3 net passes in 48, median worst error rise at most 5 µm, no new tile over 100 µm or new nonpositive triangle relative to reference.
- Auxiliary CT outcome: in the 8 × 8 cells that touch the repair use the centroids of both triangles (128 samples per patch), without a brightness window. Count trilinear CT readings below lo + 0.28 × max(25, hi − lo), with the same rim 10th/90th percentile scale for both surfaces. Target fewer dark samples for the guarded policy on each scroll. This is an off-vertex support proxy related to the fitting signal. It cannot verify papyrus or the writing face.
- Independently test the rim warning against the original mesh failures over 38 µm. Report flagged and unflagged failure counts and rates, false alarms and missed failures per scroll. Target higher failure rate among flagged tiles on both scrolls and at least half of all tiles available on each scroll. An empty group is inconclusive. Also record the first-look boundary assessment in the review.
- Internal method-masked CT pilot: 6 distinct sites per scroll, aiming for 4 eligible proposals and 2 withheld research candidates per scroll. Draw by private seeded random order within strata, fill any shortages from the other stratum. Require two common visible rim intersections in each of five horizontal slices about 80 µm apart and both paths joined to them. No reference errors, scores or votes for selection. Compare the raw candidate to unchanged Ridge, including flagged cases for diagnosis only. Balance method order per scroll. Add one repeat per scroll with reversed order. The reviewer sees neither method labels nor risk predictions. Do not share the key while the pilot is open.
- For each distinct site count the number of slices 2, 3 and 4 rated follows per method. Unclear is unconfirmed. Target more site wins than losses and no increase in total off-band plus possible-switch ratings, with each category also reported separately. Report refusal strata and repeats separately. Use initial ratings only for the primary counts. A small internal pilot cannot establish independent adoption or time saved. Any review timer is for the paired UI, never repair productivity.

## Frozen digests

SHA-256 of the input files, review random seed and source follows. No raw CT, meshes or review sessions are distributed here.

```
97a64ca5b88625cc4828175dc76ce1960c25b5945538b3d55177428cdd10a7c5  refine.py
98e11ca4f3b3a3782e09a4c96bb19185dc8add3b58d6739431b0e9affa1250c6  draw_new.py
9f43b8ecf6ae5003277c296257a81a8d84b61c13b0090476c9a73a0f83bf5eba  predict_new.py
ed40c23a01761ebe50232ea71d81a2ab8c3765e7af217ab2c67e7b8c3316d419  locations.csv
6b7a51e9590cda6844b18602e24e23b0f2df8ebb0af6d57aa367797151c374a8  masked.npy
35923000a02aec9dde5e066641178eb6c312783c3f003fcec2b0296f3ed93f87  reference.npy
32b2cee83107c42bfdc110f9998949579af2ebad6dcd358610fe60f84acc6e66  ../review-seed
```
