# Why is Scroll 5 hard for the review queue?

[Cube table](../scores/audit_cubes.csv) · [Cohort table](../scores/audit_cohorts.csv) · [Short-window experiment](WINDOWS.md)

This post hoc analysis uses unchanged v2.2 predictions, order and published masks. No training or threshold selection was performed. A strict hit is the published two-voxel, same-nearest-identity, both-endpoint and 90% coverage test after CT and mask recentering.

| Cohort | Exported | Eligible | Strict | Strict in top ten per cube | Best possible by ranking alone | Endpoint ceiling on these ten | Top ten with 4-voxel tolerance |
|---|---:|---:|---:|---:|---:|---:|---:|
| S1 development | 730 | 458 | 19 | 7/30 | 17 | 17 | 24 |
| S1 follow-up | 415 | 282 | 10 | 0/20 | 9 | 10 | 12 |
| S3 held-out 512³ | 22,659 | 9,681 | 1,534 | 58/80 | 80 | 73 | 74 |
| S5 development | 690 | 418 | 21 | 4/30 | 18 | 22 | 23 |
| S5 held-out 256³ | 525 | 91 | 7 | 4/20 | 7 | 7 | 9 |
| S5 cross-scroll 512³ | 6,668 | 3,894 | 96 | 4/30 | 30 | 13 | 20 |

The two ceilings answer different questions. The ranking ceiling is the sum over cubes of min(10, distinct source IDs with a passing eligible path), holding refined coordinates fixed. It uses annotations and is unattainable as a deployable rule. The endpoint ceiling holds the choices fixed and asks whether each endpoint could reach any sample of the same annotation within radius two under arbitrary independent moves up to 0.49 voxel per coordinate, clipped to the cube. It ignores ties, interior coverage and the actual recentering algorithm. With fixed original edge sample fractions there is a further necessary condition. Each sample can move at most 0.49√3 voxels, so at least 90% of original samples must be within 2 + 0.49√3 of some annotation. This would reduce the S5 cross-scroll top-ten ceiling to 9 of 30 for fixed fractions only.

## Different bottlenecks

- S5 held-out 256³ suffers early. Mask coverage and precision against annotations average 0.586 and 0.160 vs 0.827 and 0.248 for S3. Only 91 of 525 paths meet the 50-voxel endpoint-span filter. The two cubes have only four and three distinct IDs with strict hits. All seven are already in the top 50. Just 10 of 91 eligible paths are Y-dominant while Y-dominant annotation edges account for about 50% of in-cube arc length. These measures are differently weighted, so this is a lead for inspecting orientation-specific recall. More eligible paths and better mask support are priorities.
- S5 cross-scroll 512³ has mask coverage and precision of 0.841 and 0.257, yet its eligible strict rate is 2.5% vs S3's 15.8%. There are 38, 36 and 13 distinct passing IDs per cube. Ranking can help here. Of 30 CT-ranked suggestions, 16 have one endpoint farther than two voxels from every annotation, six have both endpoints too far, and four fail on interior distance. The four hits remain four when ignoring identity. Removing the endpoint and identity requirements together while retaining 90% spatial coverage would admit only five. Twenty match at four voxels. Nearest-ID conflicts are a minor explanation for this group.
- Boundary exposure differs. At least one original endpoint lies within two voxels of a cube face for 14 of 30 S5 cross-scroll picks and 19 of 80 S3 picks. Including all available out-of-bounds reference samples in a four-voxel halo changes none of those strict outcomes. It raises full-eligible strict counts by only 3 and 34 respectively. This tests the computational clipping rule only. It cannot restore missing traces.
- S5 cross-scroll spans are longer. Median selected span is 99.21 vs 67.48 voxels. Restricting the eligible population to span 50–100 (upper bound excluded) and both endpoints farther than two voxels from the boundary gives 41/1,361 vs 778/5,285 strict hits. Separately, Z-dominant paths give 43/2,124 vs 632/5,065, and X-dominant paths give 50/1,720 vs 596/3,149. Neither orientation nor span alone accounts for the gap.

## Image and annotation diagnostics

Averages below weight cubes equally. S5 cross-scroll and S3 have mean median annotation-edge lengths of 13.93 and 6.36 voxels. We thinned annotations in both alternating phases, keeping all degree-one endpoints and branch nodes, then replayed unchanged queue comparisons. S3 spacing rose to 12.44 and 12.49, with strict top-ten hits falling to 54 and 49 of 80 and top-fifty hits to 184 and 189 of 400 from 203. This perturbation cannot model systematic differences in how humans traced fibers. It does show that lower reference sampling density alone need not reproduce the observed deficit.

We sampled 8,192 equal-arc quantiles of annotation edges clipped at least six voxels inside each cube. A transverse ring has 16 equally spaced rays normal to its edge. Mean CT center minus radius-six ring intensity, divided by the stride-four volume 95th–5th percentile range, is 0.254 on S5 cross-scroll and 0.335 on S3. At samples whose nearest rounded voxel is foreground, the median transverse binary mask centroid offset, averaged over cubes, is 1.35 vs 0.94 voxels. The centroid uses trilinear samples at radii 1–4 weighted by radius and mask value. The CT centroid uses positive intensity above the radius-six median. Annotation arc outside the box averages 19.3% vs 10.6%. These are descriptive scan, alignment and annotation differences. They establish neither a scanner cause nor a global registration error. A physical explanation requires a separate acquisition or tracing study.

## Reproduction

Use the pinned ScrollGT and repository versions. Set `GT`, `REPO`, `CT` and `NML` to absolute paths for the upstream checkout with data, Papyrus Ridge repository, verified TIFF directory and digest-checked full NML exports. Run from the repository’s review directory. See [CENTERS.md](CENTERS.md) for full exports.

```sh
export PYTHONPATH="$GT/src:$REPO/review:$REPO"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
work=$(mktemp -d)
python audit_inputs.py "$GT" "$CT" "$work/inputs.csv"
python audit_paths.py "$GT" "$CT" "$NML" "$work/paths"
python audit_spacing.py "$GT" "$CT" "$NML" "$work/spacing.csv"
python audit_summary.py "$work/inputs.csv" "$work/paths" "$work/spacing.csv" "$work/report"
diff -u ../scores/audit_cohorts.csv "$work/report/audit_cohorts.csv"
diff -u ../scores/audit_cubes.csv "$work/report/audit_cubes.csv"
```

The paths script reads frozen orders and verifies original and refined counts at both tolerances on every cube. The spacing script checks the unaltered references before the sensitivity test. The input script uses published component scorecard values. The tables store cube means for input quantities and cube median edge lengths, pooled counts for events and pooled medians for path geometry. Paths from the same cube are dependent. All data are public and previously inspected. These analyses are exploratory, with no independent or blind validation.
