# PHerc. 814 · Boundary support test · 28 December 2026

## Purpose and limits

A correct interpolation can preserve a misplaced edge. Screen the two observed rings before any fill. Detect a specific risk, a point in a dark trough with brighter CT bands on both sides. Never snap to a brighter band. An intact writing face can be at an interface. HOLD is a request to stop and inspect the source. REVIEW still requires inspection. No detector can establish sheet identity from this comparison.

Development includes all prior work on this scroll, particularly H01 and N01. The owner flagged the anchors in both sections, and reports an external reviewer agreed. No independent response file has been scored. These reports motivated the method. They are excluded from testing, as are all 30 earlier windows. Previous results and policy stay unchanged.

## Freeze sequence

First lock this plan, the frame and detector, old-rule comparator, scorer, CT sampler, independent verifier, transforms, geometry selector and exposure ledger in local Git. No fresh candidate draw, CT or outcome measurements before that lock. Then commit the deterministic draw and masked rings before native acquisition. Commit all 9.362 µm predictions with their hashes before acquiring any 2.399 µm comparison CT. Read metadata and previously known masks only before each stage. No replacement, retuning or exclusions based on results. If transport fails, retry identical addresses. If insufficient data remain, report the shortfall. Local Git establishes a reproducible record without external time certification.

## Selection

Use the four 2025 original families in draw.py with prior geometry inventory and no previous study window. Take up to four complete 11 × 11 tiles per family, in SHA-256 order, from non-overlapping blocks starting at row and column zero. Remove the interior before calculations. Reject overlap with prior screened patches, spacing or orientation defects, measured vertices less than 1.5 mm from any selected tile, or middle-scan XY radius above 0.88 of the half-width. In each of three frames keep at least 0.50 mm distance between the 300 µm padded box of the new rim and the historical CT block ledger. This includes the separate fine scan even though it is unused. Do not download previously used level-zero blocks. New CT regions on one scroll are not independent scrolls or a human holdout. These tiles simulate a redraw on an intact mesh. No mesh serves as physical ground truth.

## Rule fixed before the draw

Use row and column differences on the two rings only, one-sided where needed. At each of 72 vertices sample native CT along the normal from −144 to +144 µm every 8 µm, both at the point and at four 36 µm tangent offsets. No prediction uses the interior. An unobserved interpolation corner of positive weight invalidates the profile. Use pointwise medians of the five traces, normalize to pooled valid 10th and 90th percentiles, clip, smooth with a one-sample Gaussian, and average the central three samples. DARK means support ≤0.32 and peak support in each of the two 32–144 µm flanks ≥max(0.48, central support + 0.30). WEAK covers remaining support <0.28. Missing CT or a pooled range <30 gives UNKNOWN. Hold the tile on any unknown, any DARK central transect endpoint (5,1 or 5,9), 12 or more DARK or WEAK points, or a circular run of three such points on the inner ring. The other result is REVIEW.

Compare the signal component of the earlier ct_align rule on identical normal lines. Use five-sample means, its 10th and 90th percentiles and minimum scale of 25, a 1.25-sample Gaussian, and flag if the maximum within ±24 µm is <0.28. Its tile test uses contrast, missing values, counts and runs, without the two endpoint rule or a bending test. This isolates the signal rule, not the complete old program.

## Predefined comparison

Independently sampled 2.399 µm CT via the official inverse r2 map. Use mapped ring tangents. Around each location, take the median of five samples at 0 and ±12 µm on each tangent every 3 µm along the normal over ±150 µm. After a five-position median filter, compare the median within ±6 µm to the peak on either side between 30 and 150 µm. The reference event requires BOTH peaks at least 40 raw intensity units brighter. This is cross-scan corroboration of dim surroundings, not a label of right or wrong sheet, or a distance to a better repair.

Compare DARK to all other observed vertices on shared valid coverage. Report excluded counts. For every tile containing both groups, subtract the comparison event rate on other positions from that on DARK. Weight these differences equally. Report pooled precision, sensitivity, F1, confusion counts, all holds and two-endpoint counts. No independence claim for vertices. Require ≥12 tiles, ≥90% shared vertices, ≥8 tiles with both groups, mean difference ≥0.20 and positive on a majority of mixed tiles, pooled precision ≥0.60 and sensitivity ≥0.40 for corroboration. A stronger bar for improvement also requires F1 at least 0.05 higher than the old weak flag and ≤75% of tiles on HOLD. Any failure remains a failure. Exceeding both bars still requires human assessment before deployment. No proposed move, export, training or ink inference in this experiment.
