# Development protocol · 30 December 2026

This engineering exercise uses previously viewed data. All selections and thresholds are exploratory. Do not use these cases as independent validation.

**Input scope.** Allow only three native frames. Use the six selected start-pack patches on PHerc. 139 and the four published VOLUTA proposals on PHerc. 1667. Include the reported t064 jump on VOLUTA PHerc. 139 as a locator check. Keep the projects' winding numbers, index grids and scan frames separate. Compare native vertices to triangles in scanner coordinates. A warning is a reason to inspect the CT. Unrollings can share a mistake.

**Decisions.** Keep all source files immutable. Return KEEP for stable inputs, REDRAW for a bounded preview for human inspection, HOLD for unsafe or insufficient evidence. Never certify a new sheet assignment. Never cross a known cut. Retain weak neighbours in diagnostics so that deleting warnings cannot make distances look larger. Exclude them from recommendations. In particular, reject a proposed move if any original point already touches or passes a neighbouring sheet. In an early synthetic check a point on or past a neighbouring plane could be redrawn. This is now a required rejection test.

**Selected examples.** Show results for the original geometry, a minimum-bending proposal and a frozen Ridge proposal even if source confidence prevents a recommendation. Withhold preview coordinates on locked interiors, missing inputs or a declared tear. Compare both complete redraws with a conservative, single-vertex repair for isolated deviations and with keeping the source. Record every hold. Verify all six sampled fingerprints against the archived proposals. No human disposition enters the detector.

## Paired perturbation check

Fix this check before running the paired experiment. Work on the original PHerc. 1667 t036 and its two neighbours, away from the reported jump. Split the target into 4 row bands by 6 column bands. In each, take the fully mark-1 square of 11 by 11 nearest the band centre (row-major tie). The whole square must fit inside that band and be outside the 31 by 31 box centred on row 304, column 190. No search by method output or neighbour support. Log empty bands.

For each window compare unmodified, a single displaced vertex and a smooth offset. Compute the unit normal at the centre by the cross product of central column and row differences. Alternate signs by occupied band order. Inject 45 µm along this normal at the centre or multiply that displacement by exp(−(r²+c²)/4.5) inside the 7 by 7 interior, relative to its centre. Hold the other vertices fixed. Give the same centre in all three tasks. Use copies only.

Measure maximum 3D error across all 121 points against the unmodified XYZ. At most 15 µm counts as recovery. Report REDRAW, KEEP, HOLD, any changes to controls, recovered and worsened windows for the complete policy and raw alternatives. The reference is a public reconstruction, not independently verified papyrus. The test starts at a supplied site and cannot measure discovery performance, true sheet identity or character recovery. No threshold tuning on these outcomes.

## Second, point-only experiment

The first paired exercise held every case, including every intact input. The ungated point estimate was often accurate on displaced vertices. We therefore separate single-point correction from patch review. The point API is for a caller who knows a defect is isolated to one vertex. It must never serve as a fallback after a patch refusal, at a known sheet jump, tear or fold. Require an explicit isolated-site declaration. Require all nine native points trusted and unlocked, 4 opposite midpoint estimates agreeing within 10 µm, a central displacement of 30–75 µm, both trusted adjacent surfaces bracketing all nine points before and after, minimum 30 µm clearance, a sound local fit and improvement of at least 15 µm in the larger central deviation from the rim's two median gaps. The final deviation must be ≤25 µm. Reject if either side crosses the local tangent plane. Geometry only.

Assess on a different development grid, VOLUTA PHerc. 139 t064, at the 4 × 6 band centres using the same selection, signs, displacements and scoring as above. Exclude the 31 by 31 box at (85, 477). Include smooth offsets out of scope to check for inappropriate moves. Do not tune on results. Preserve the original full-window results unchanged. Neither experiment is a blind comparison.
