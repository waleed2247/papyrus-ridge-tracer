# Blind contact test on PHerc. 139

This plan precedes construction of the twelve real patches. The test asks whether a surface grown from **one point** stays with a concealed, hand-traced fibre at a sheet contact. The contacts were deliberately selected for difficulty. This cannot measure prevalence in the scroll. It differs from the [strip extension test](../fibers/coverage/rescue/external/RESULTS.md), where a whole starting strip was given.

## Inputs and single submission

- Twelve ordered XYZ starts, numbered 1 through 12, supplied by the external evaluator. Original CSV SHA-256 `0f34334b46186881b85afe56df83380c6488aec2f8d91583e42360045666e384`. Keep the original list with the evaluator. No manual continuation, reference unrolling, published turns, fibre predictions, or competing patches may enter the fit.
- Use the public CT of PHerc0139, volume 20250728140407, level zero voxel pitch 9.362 µm. Levels 1 and 0 only. Each crop extends at least 3 mm in each axis. Record raw chunk hashes. Centre every patch at the supplied voxel, in XYZ order. No direction is given. Grow a disk covering both sides in every tangent direction.
- Estimate a tangent frame from the local CT structure tensor. March radially using pooled CT gradient directions at level 1. Reconcile those paths with a smooth single-valued height over the seed tangent plane, using local level 0 gradients, robust slope fitting and a bending penalty. Anchor the supplied centre exactly. Never jump to the strongest nearby intensity peak. Lock code after synthetic checks and before fitting any real starts.
- Produce **one** dense TIFXYZ prediction per start with nominal five-voxel grid spacing and a 121 by 121 canvas. Limit the footprint to a radius of 300 level-zero voxels (2.809 mm) from the seed, with invalid values outside. Store full resolution XYZ in the original scan. No alternate, manual repair, trimming based on quality, or replacement for a difficult start. Report any missing or invalid output among the twelve.
- Lock file digests before the evaluator discloses outcomes. Return predictions without a ranking or overlays. Keep the evaluator blind to warnings during adjudication.

## Secondary review experiment

Use the 90th percentile absolute normal-height change from the initial level 1 radial estimate to the final surface, in the 1–2.5 mm tangent annulus. Rank higher values first and break exact ties by lower case number. Prioritize four of twelve for review. This measures sensitivity to the fitting procedure. Both stages could follow the same incorrect sheet. Score this ranking against the eventual outcomes and compare with referring four random starts, whose expected failure count is one third of all twelve failures when every outcome is known.

Separately, apply the existing unmodified OneSheet v0.19 cutter to the stride-four disk. Refer if it refuses or retains less than 80% of eligible quads. Report unavailable evidence separately. No score from either diagnostic can change a patch. A single starting point supplies no known half to score against new growth. The previous four-check rule is **not** being validated here.

## Requested external judgement

Use the intended hand-traced direction chosen before opening the predictions. Keep the two directions separate if both are scored. Judge the fibre along its path from the start, particularly the first 2 mm. Report whether it stays on the patch through 2 mm, the first clear departure distance, and whether it is still supported toward 2.5 mm when the trace continues that far. Record ambiguity, insufficient trace and lack of patch coverage separately. A contact alone may leave the identity ambiguous.

Primary count is confirmed retention through 2 mm out of all 12 starts. Also give the evaluable denominator and individual results. Never count an early exit, ambiguity or missing result as confirmed retention. A return after a clear departure does not erase the departure. The evaluator's own judgement and tolerances should accompany the result. These are proposed reporting conventions, pending the evaluator's agreement. A hand fibre constrains one path, not the entire patch.
