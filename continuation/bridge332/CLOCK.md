# Timed correction of short CT traces

Prospective pilot 1. Locked before building the packets or collecting timings. The earlier Sheetstack A/B review asked which rendering looked better. It supplied no reference path or timed editing comparison. This study concerns guide-line editing, a different task. No prior reviewer decisions, Sheetstack choices or timing cutoffs are used to select sites.

## Recruitment, assignments and exposure

One project operator can complete the pilot. A second operator can take the complementary packet. Report operators separately first and state their project affiliation. Never give one operator both packets. Do not use our own software tests as participant data. Use the same device throughout a run. Record device and prior exposure separately if available. Each operator gets two unscored examples and 24 timed windows. This is an exploratory test with 12 matched pairs, not a population estimate.

Data are the same 51 PHerc. 332 public Lasagna-assisted slice paths used for earlier experiments, scan 20251211183505. Use different intervals H and I centred at −6,672 and +6,672 native voxels of arc from each path midpoint. Each interval is 1,000 voxels long (2.399 mm). The intervals are disjoint along the path from A through G. Nearby anatomy and CT context can overlap.

Define h(text) as the hexadecimal SHA-256 of UTF-8 "ridge-clock-1/" plus text. Sort the 51 line codes L01 through L51 by h(code). Use the first two for practice, the next 12 for scored pairs. Each line contributes both signs. No substitution for poor performance. The first 12 scored trials use each line once. In that order assign the combinations H/straight, I/guided, H/guided, I/straight cyclically three times. In the second block repeat the line order and invert both sign and method. Packet 2 swaps methods throughout. Practice uses H/straight then I/guided before the swap. No operator sees a scored window twice.

## Editing

Give the operator five accurate guides dividing each window into four equal arc lengths. Display each interval on its own chord-aligned CT section. The same images, endpoints, edit controls, default zoom, colours and timing rules apply to either method. No reference interior, score, method name, baseline comparison or answer key enters the interface. Trace shape can reveal method identity. Treat assignment as concealed by name only.

The straight start joins the endpoints. The guided start applies the previously frozen length rule from confirm.py to each interval. If a proposed line is unsupported, use a straight initial line and count that fallback. Each add on an interval replaces its initial suggestion with straight segments through all points the operator has placed on that interval, in chord order. The two arms share this manual correction behaviour. Clear restores the suggestion for that interval. Undo reverses an add or clear. A user can accept the initial line, edit and finish, or declare the window untraceable. This tests the value of the starting suggestion. The user receives no correctness feedback during the trial.

## Time and scoring

Preload images. Begin timing when the operator opens each window. Count all elapsed time through submission, including inspection, hesitation, active idle, background time, correction, undo, skips and rejects. Exclude practice, data preparation and rest between windows. Log hidden time. Cap each trial at 90 seconds, count a timeout as 90 seconds and score it as a failure. Never restart a failed case. The timer does not pause on loss of focus. Report incomplete or interrupted runs separately. No analysis of just the completed successes.

Primary outcome per arm is 3,600 × 2.399 × fully passing windows / elapsed seconds across all 12 assigned windows. A pass requires completion within the limit and a maximum symmetric distance ≤38 µm between the exported native XYZ line and the reference, sampled at steps ≤1 native voxel using bench.error. Distances measure geometric agreement with the assisted paths. They do not establish physical sheet identity or recto alignment. Our practical target is at least 10% higher reference-matching line mm per timed hour with at least as many whole-window passes as the straight start. Require a positive control rate for a percentage gain. Do not substitute the secondary metric.

Also report elapsed seconds, completed windows, skips, timeouts, edits and per-span yield (0.59975 mm per passing span of a completed window). Report the full numerator and denominator. This excludes the cost of initial anchor placement and cannot establish finished area per hour, ink readability or a comparison against production VC3D. The complementary operator is needed to check the same sites with the opposite assignments.
