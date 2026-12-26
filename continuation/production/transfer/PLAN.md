# Does the PHerc. 139 correction transfer to PHerc. 332?

This test is fixed before running either GrowPatch or the refiner on these 53 PHerc. 332 inputs. We already know CT-only results on the windows. This tests a method on a different scroll. It is neither a blind study nor an official leaderboard.

## Frozen intervention

Use the [same smooth correction](https://github.com/waleed2247/papyrus-ridge-tracer/blob/4411f48353f5ddcceb1b9a15ef5c666f9fa90260/continuation/production/coherent.py) with its two-voxel bound, calibration, vote requirements, fade, filter and shrinkage unchanged. Use the same upstream GrowPatch wrapper, VC3D e5707e4, one thread, RNG 0 and no grid expansion. Compare its registered output with a single smooth pass on that same output. No guides. Allow only scan-specific grid metadata, source paths and array shape to change. Use PHerc. 332 scan 20251211183505, L2 XYZ and 9.596 µm pitch. The M7 prediction is already at that resolution at its own Zarr level 0.

## Cases

* Primary cohort is all ten previously used ATLAS windows, five in each z band. Report the bands separately as well.
* Secondary cohort is all 43 previously selected graph windows in the guide study. Score the entire growth even in the former guide neighborhood. These automatic references can themselves be wrong. Keep this cohort separate from ATLAS.
* The [case manifest](cases.csv) includes each reference hash and seed hash. Each input has a checked 40 × 40 strip and a 40 × 40 target at nominal 47.46 µm spacing, about 1.90 mm per side. Preserve the upstream 144 × 144 padding and strip it for comparison. The wrapper receives only the checked positions, the masks and the public predictors. The reference is used for scoring. These windows test short growth. They cannot establish transfer of the 15.2 mm result. Nearby patches may be related.

## Decision

For each cohort compare the mean upstream score, total number of bad sites, total connected area and failed windows against the paired unmodified runs. Require **higher mean score, fewer bad sites, greater connected reference area and no increase in failed windows**. Judge the primary cohort independently. Publish per-window gains and losses, including sites going from passing to failing. Also count windows passing the earlier three-part rule (higher score, no extra bad sites and no lost connected area).

Use all 1,600 growth sites per window. Use the pinned upstream CPU scorer with default spacing 13 × 9.4 / 9.596 voxels as in the previous 332 study. A bad site is uncovered or at least half the spacing away in the normal direction. More than 160 bad sites is failure. Count physical reference area only on growth quads with all corners passing and connected by shared edges to the first new column. Score full registered output including any upstream bridging. Report the pre-bridge coverage. Count complete GrowPatch failure or zero coverage as 1,600 errors and zero score and area for both arms. A calibration refusal keeps the input, scored as unchanged. Stop on unexpected registration, missing data or invalid geometry and fix the input problem before scoring. No case replacements or parameter search. Neither the score nor the area measures physical identity or human effort.
