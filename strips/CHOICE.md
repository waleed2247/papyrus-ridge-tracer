# Choose a local CT tracker from the starting band

Which direction should a surface follow after it leaves the last checked row? We use a small part of the known surface to test four predictions. The method with the smallest error at the end of that band gets the next 200 rows. This works without a fiber mask, training labels or scroll-specific switch. The [CPU exporter](EXTEND.md) writes all four fits so the choice can be inspected.

[All controls and per-cube results](CHOICE_RESULTS.md) · [Every decision and pilot error](choice.csv) · [Scroll 5 demo](EXTEND.md) · [Scroll 3 transfer](TRANSFER.md) · [Failures with fiber guidance](PATCH_FIGURE.md)

| Scan | Extensions | Original CT → band selection, competitor hits | Mean absolute Y error, voxels | Tracks with a sustained error |
|---|---:|---:|---:|---:|
| Scroll 5 | 97 | 42.290% → 22.915% | 13.916 → 6.861 | 78.33% → 51.28% |
| Scroll 3 | 201 | 14.597% → 12.637% | 12.554 → 11.628 | 46.21% → 39.66% |

The selection lowered both the pooled hit rate and mean depth error in each of the eight cubes with eligible tasks. Across 298 directional extensions, the hit count fell on 192, tied on 52 and rose on 54. On the two scrolls the best fixed methods scored 22.686% and 12.497% respectively. The automatic rule came close to those two different choices. The original CT comparator is our own narrow regression tracker. We have no direct comparison to a production VC3D or spiral-fit workflow.

## Why compare four methods?

In the [original Scroll 5 patch test](PATCHES.md) we used a Gaussian integration scale of 2.5 voxels and a least-squares slope. Adding fiber offsets reduced errors, but a tangent control at identical positions did better on the primary measure. We then made two simultaneous changes to CT tracking. That combination helped on Scroll 5 and hurt on Scroll 3. Separating the changes produced a useful distinction.

- **Support.** At each step, estimate image gradients with Gaussian derivatives at σ = 1.2 voxels. Integrate products of derivatives with either the original Gaussian or three consecutive 19 × 19 × 19 box filters, effective σ = √90 per dimension. Wider support lowered the pooled hit rate on both scrolls with either slope formula.
- **Slope.** Use the gradient tensor in the advance–Y plane and add one to the YY entry. Regression predicts −Jᵢᵧ / (Jᵧᵧ + 1), with i the advance coordinate and the entries here taken before regularization. Principal direction predicts the tangent perpendicular to the dominant regularized gradient, with angle ½ atan2(2Jᵢᵧ, Jᵧᵧ + 1 − Jᵢᵢ) from Y and slope minus its tangent. Both slopes are clipped to ±1.6. Principal direction helped on Scroll 5 and hurt on Scroll 3 at both support sizes. See [Scroll 5 rows](ablation.csv) and [Scroll 3 analysis](TRANSFER_ABLATION.md).
- **Selection.** Start at row 0. For each candidate, propagate 23 steps with transverse Gaussian smoothing at σ = 1 and compare the last predicted row with supplied row 23. Choose the smallest mean absolute Y error over its 224 sites. In an exact tie the order is narrow regression, narrow principal, wide regression, wide principal. Compute pilot fields on the first 56 planes, including CT context for gradient estimation. No mesh depth after row 23 enters prediction. Restart from the supplied band to score rows 24–223. All methods use identical CT and initialization. The selector is CT-only. Extra fits with fibers are separate review alternatives.

## Interpreting a hit

We can evaluate a site when another reference surface lies 10–36 Y voxels from the intended one. Count a hit when the prediction lies within seven voxels of any competitor and at least two voxels closer to it than to the target. A sustained error is eight consecutive hits on the same transverse track. The hit percentage pools assessable sites. Mean absolute depth error covers all test sites, including large misses far from every known surface. Full geometry, eligibility and boundaries are in the [patch protocol](PATCHES.md).

These are local geometric proxies. Mesh gaps can split a real winding. Nearby contacts below the separation threshold are outside the primary measure. A 224-voxel side spans about 1.77 mm in projection. Many positions are reused across directions and windings. Two of eight Scroll 3 cubes had no eligible tasks. Excluding the two cubes with questionable CT profile peaks left 191 Scroll 3 tasks and 14.139% → 12.655% hits. The two Scroll 5 cubes contribute very different absolute errors. A low hit rate does not establish legibility or a safe whole-scroll path.

This is an exploratory follow-up. We had inspected both original diagonal comparisons, and the Scroll 5 four-way grid, before designing the pilot rule. The same rule was then applied to every eligible task. Local checks and complete paired records cannot substitute for untouched regions and an independent unwrapper. A useful next test is a preselected sheet contact with a confirmed continuation and an operator's usual fit from the same band.

## Reproduce

Generate the two Scroll 5 and eight Scroll 3 mesh files as described in [the strip guide](STRIPS.md). Set `CT` and `MESH` to the verified CT and triangle directories. The following commands use no manual skeletons. The scripts verify the two previously computed comparisons and use fresh output paths.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
work=$(mktemp -d)
python strips/ablation.py "$CT" "$MESH" "$work/ablation.csv"
python strips/transfer_ablation.py "$CT" "$MESH" "$work/transfer_ablation.csv"
python strips/choose.py "$CT" "$MESH" "$work/choice.csv"
for file in ablation.csv transfer_ablation.csv choice.csv; do
    cmp "strips/$file" "$work/$file"
done
python strips/choice_report.py > "$work/CHOICE_RESULTS.md"
cmp strips/CHOICE_RESULTS.md "$work/CHOICE_RESULTS.md"
```

The final command pair reads the checked-in per-task files after comparing them. It validates task identities, all alternatives, shared denominators and the minimum-error choice. Compare the [hard cases](PATCH_FIGURE.md) as well as the [example where wide support worked](WIDE_FIGURE.md).
