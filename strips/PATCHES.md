# From a starting band to a 224 × 224 surface

Can Ridge paths help a CT tracker stay on the intended winding? We tested 97 directional patch extensions in two real Scroll 5 cubes. Each fit starts with the same 24 rows of known surface, then predicts the next 200. The proxy for a possible sheet error is a position that ends up close to a competing winding and appreciably farther from the intended one.

**Ridge guidance reduced the pooled competitor-hit rate from 42.29% to 39.19% compared with CT alone.** It helped on 66 tasks, tied on 19 and hurt on 12. A simpler control that used the same path locations but continued the initial tangent did better overall at 38.38%. Reflecting the fiber offsets around that tangent gave 39.26%. These results do not establish that following fiber curvature caused the gain.

The difference depends on where we measure it. The mean absolute error at the far edge was 24.30 voxels with Ridge, 25.21 with the tangent control and 26.52 with CT alone. Error remained high, particularly when extending along X. We have no evidence from these two cubes that this tracker is safe to run over a whole scroll.

[Paired results and exclusions](PATCH_RESULTS.md) · [All task metrics](patches.csv) · [Illustrated gains and harms](PATCH_FIGURE.md) · [Design fixed locally before scoring](DESIGN.md)

## Wider CT follow-up

After this original comparison we tested wider integration and a different slope calculation. The [wide principal-direction results](WIDE_RESULTS.md) used the same 97 tasks. [Every per-task score](wide.csv) and [instructions for both estimators](WIDE_FIGURE.md) are available. Reuse the summary and audit commands below on the wide run directory. These two changes had different effects on Scroll 3. See [the four-way comparison and the automatic choice](CHOICE.md).

## Geometry and eligibility

We used the public CT cubes `s5_06994_00994_04994_512` and `s5_07994_01994_05494_512` and the same fitted winding meshes as the [strip study](STRIPS.md). We selected the cubes for mesh coverage. The surfaces are reference proxies. They can contain errors or share information with the scans or paths. This is a local propagation experiment, without independent ground truth for physical sheet identity.

For each winding, intersect the projected triangles with integer ZX coordinates, interpolating Y barycentrically. Keep only depths within the cube. Treat a missing intersection or multiple depths differing by more than 0.05 voxel for one winding as unavailable. Use four disjoint 224 × 224 tiles per cube, with Z and X origins independently chosen from 32 and 256. Try each in increasing Z and increasing X. Every target height must be available and lie in [5, 506]. Neighboring depths can differ by at most two voxels along either axis. Require an assessable competing winding at half or more of the test positions.

Eligibility uses the complete mesh, including positions beyond the starting band. The tracker receives only the starting band, image data and optional Ridge paths. No reference heights ahead of the band enter the fit. The far edge is free. Directions reuse tiles, and different windings can overlap in the image. The 4,345,600 test sites are repeated measurements within just two cubes.

## CT tracker and matched controls

1. Let Y be the depth and let the advancing coordinate be Z or X. Compute Gaussian image derivatives at σ = 1.2 voxels. Smooth their products at σ = 2.5 to obtain the local structure tensor J. Predict one step using the least-squares slope −Jᵢᵧ/(Jᵧᵧ + 1), where i is the advancing direction. Clip the slope to ±1.6 and interpolate in Y at the current surface. CT-only tracking has no further depth observations after the starting band.
2. Construct all verified Ridge v2.1 NML paths with endpoint span at least 50 voxels, with the [combined fractional adjustment](../review/CENTERS.md). There is no queue cutoff or score-based selection. Examine monotone pieces in either direction that cross the last seed row (index 23) and continue for at least 12 voxels inside the tile. Require the interpolated crossing to be within six Y voxels of the supplied surface. Stop a piece at its first reversal or exit. We obtained 195 uses from 187 distinct cube-local seeds. All 15 tasks without a usable path remain in the comparison.
3. Anchor each accepted piece to the last supplied depth at the crossing. **Ridge offsets** follow its relative change in Y. **Initial tangent** follows a plane through the same anchor, using the last 12 supplied rows for its forward slope and the transverse derivative at the boundary. **Reflected offsets** mirror the Ridge depths about that plane. These two controls use the same crossing test, projected positions and lengths as Ridge. Both therefore retain path placement information.
4. Blend nearby proposals at each forward row with a transverse Gaussian of σ = 4, truncated at ten voxels. Clip the difference between weighted target and predicted depth to ±6. Move by 18% of that residual times the summed weight capped at one. All four methods then smooth across the row at σ = 1 and clip to the cube depth range. There were 415,365 test sites with direct cue weight. Any difference can propagate beyond them.

## How to read the outcome

A test position is assessable if the nearest competing winding lies 10–36 Y voxels from the reference target. Of these 3,815,196 positions, count a hit when **any** competitor is within seven Y voxels of the prediction and at least two voxels closer than the target. The primary rate pools hits over assessable sites. A sustained error is a transverse track with eight or more successive hits. Report absolute Y error and agreement within six voxels over all unseeded positions, including those without a nearby competitor.

A fit can miss the target and also miss every competitor. Such a failure increases absolute error without triggering the hit rule. These metrics measure local geometry and do not demonstrate legible text, successful flattening or correct winding number in a full reconstruction.

## Reproduce

Use the [pinned checkout](../REPRODUCE.md), [CT cache](../CT_DATA.md) and Scroll 5 meshes from the [strip protocol](STRIPS.md). Set `GT`, `CT` and `MESH` to their respective directories. Use a fresh output directory. With a verified directory of complete NML exports, append `--nml-dir "$NML"` to the first Python command to avoid retracing. The default single worker keeps peak memory lower. Two workers can process the cubes concurrently.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
python strips/patch_study.py "$GT" "$CT" "$MESH" patch-runs --save-maps
python strips/patch_summary.py patch-runs --csv rebuilt.csv > rebuilt.md
cmp rebuilt.csv strips/patches.csv
cmp rebuilt.md strips/PATCH_RESULTS.md
python strips/audit_patches.py "$CT" "$MESH" patch-runs
```

Omit `--save-maps` and the last command for scores alone. The optional local NPZs contain sampled CT and mesh arrays. Keep them under the source data terms. Each file uses cube-local Y depths in ZX array order. `heights`, `flat` and `wrong` have a leading mode axis. `flat` is interpolated CT at the estimated depths, rounded to uint8, without geometric area correction. `competitor` is the closest alternative to the target. The hit calculation checks all other windings. The audit tests the seed band, competitor visibility, hit maps, mean error, near count and intensity samples for every mode.
