# Closed surface repair · prespecified reconstruction test

27 December 2026. Freeze before fitting or scoring. Public metadata, grid sizes, mask counts and spacing inspected first. A Villa build check used one tile from the first training mesh. No operator data or results from the timed tracing study enter this test.

## Use case and limits

An operator can identify a small untrustworthy region and can verify two intact rings around it. Can we reconstruct a better local surface inside that boundary? The input is an 11 × 11 native TIFXYZ tile. Never supply the central 7 × 7 to either automatic solver. A separate assisted experiment gives **both** methods just one more measured XYZ, the exact centre vertex. That is an ideal guide and costs no measured user time here. No invented scrolls, injected noise or simulated jumps. These are withheld real mesh coordinates. They are a proxy for a repair on a surface with a reliable rim. They cannot validate a rim that already changed sheets.

## Data and overlap

- Use Sean's ten PHerc. Paris. 4 public GP segments in time order, native scan 20230205180739 at 7.91 µm. Discard invalid vertices and both sides of every cross-segment proximity within 250 µm in native XYZ. This can remove distinct nearby sheets. Require the entire 11 × 11, including both rings, to survive. In each mesh select the row and column residues modulo 11 with the most eligible nonoverlapping tiles. Break ties by smallest row, then column. Inspecting the counts before the freeze motivated the residue choice, so all 10 GP segments can contribute.
- Fit only on the first three GPs (20230702185753, 20230929220926, 20231005123336). Test on the other seven. No train/test split by random vertices.
- External transfer to PHerc. 1667, segment 20260612121456, 2.399 µm t2 grid in scan 20251217075048. Apply the same tiling to rows [128,500) and columns [6000,8500) to steer clear of the outer windings. Public reference with uncertain provenance. Its construction may itself smooth imperfections. Report the two scrolls separately. The grids both sample at roughly 0.16 mm per step. Adjacent tiles are correlated.

## Frozen methods

- Reference implementation is the actual [Villa inpaintSurfaceHoles source](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/volume-cartographer/core/src/InpaintSurface.cpp) from vc_tifxyz2obj --inpaint. Compile separately with its original options, inferred spacing and default iteration budget. Fill one isolated tile per call. Do not conflate this with VC3D GrowPatch.
- Controls are discrete harmonic extension and minimum squared bending (second differences in rows and columns, twice the mixed first difference energy on elementary squares).
- Papyrus Ridge fits a **linear residual correction** to minimum bending. Regress missing-point residuals on deviations of the known points from their least-squares affine grid. Use the same map on XYZ, all training tiles with both row and column reflections and their composition, no axis swap. L2 penalty is 0.002 times the mean diagonal of the feature Gram matrix. Fit one map per guide condition. No CT, test interiors, metadata, tuning, case rejection or fallback enters these maps. Compute in float64, export float32. Save maps and prediction digests before scoring. A failure to complete a solver blocks the corresponding comparison.

## Outcomes

Primary, no guide. A passing tile has all 49 reconstructed vertices within 38 µm Euclidean distance of the corresponding original XYZ. Use the same tolerance as the short line study, here with fixed grid correspondence. Win requires more passing tiles and lower median worst-vertex error than Villa **on each scroll**. Report paired recoveries and regressions, counts above 100 µm, 95th percentile, normal-direction displacement, and local triangle orientation reversals relative to the held-out reference. Report all cases, regardless of runtime quality guards. Repeat with the one supplied centre point and include the geometry-only controls. Any single-site or budget analysis is exploratory. Keep all results even if the method loses.

For visual inspection, include the largest reduction and largest increase in maximum XYZ error plus a typical case per scroll (nearest the median paired improvement). Provide the CT and reference context. Explicitly keep human review, visible writing-face fit, true sheet continuity, usable area per hour, real existing holes and downstream spiral quality separate from the geometric benchmark.
