# Refining GrowPatch across five continuous PHerc. 139 surfaces

**Our frozen M7 refinement improved the benchmark score and connected reference area on all three follow-up windows.** On those three it brought 5,022 positions inside tolerance and pushed 584 out, gaining 11.37 mm². Two still failed the benchmark. If you already use GrowPatch, the most useful next test is to compare the original and refined meshes side by side before accepting any edit. The CT-only tracker remains too unreliable for these long extensions.

[Try the TIFXYZ refiner](REPLAY.md#start-with-a-registered-growpatch-surface) · [Replay a complete trial](REPLAY.md#run-vc3d-and-both-corrections) · [Paired results](direct.csv) · [Run settings and export hashes](runs.csv) · [Second numerical check](direct-check.csv)

## Same starting strip, same continuous target

Each row compares one new VC3D GrowPatch run with two separate edits to its registered output. All three use the same approved strip and growth mask. Each target spans about **15.2 × 15.2 mm**. We used all five eligible windows, including the least successful one. Published scores were known. This is a comparison on public data, with no blind or external verification claim.

| Trial | Published G | Our G | G + snap | G + smooth | Errors before → smooth | Fixed / harmed | Connected gain, mm² |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · w056 L0 | 79.09 | 78.65 | 78.93 | 79.29 | 12,573 → 12,504 | 634 / 565 | +0.15 |
| B · w057 L1 | 90.42 | 90.42 | 96.25 | 95.69 | 2,130 → 1,578 | 559 / 7 | +1.71 |
| C · w057 L0 | 79.70 | 79.46 | 87.13 | 86.83 | 6,160 → 4,388 | 1,818 / 46 | +4.47 |
| D · w058 L0 | 73.37 | 73.41 | 80.35 | 80.36 | 15,550 → 13,629 | 1,961 / 40 | +4.87 |
| E · w058 L1 | 57.82 | 55.73 | 57.03 | 57.86 | 37,201 → 36,456 | 1,243 / 498 | +2.02 |
| **Mean score or total** | **76.08** | **75.53** | **79.94** | **80.01** | **73,614 → 68,555** | **6,215 / 1,156** | **+13.23** |

Fixed and harmed count transitions across the geometric tolerance for smooth versus our G. Totals use unrounded areas. The direct scores differ from published G on four windows by up to 2.09 points. We cannot establish the cause from published totals. Each smooth comparison uses the very same GrowPatch output as its baseline.

![Categorical error maps at each of five locations. The fourth column shows both improvements and regressions from smoothing.](direct.svg)

* **The original correction failed.** On A, snap improved the score but fixed only 451 positions while harming 732. It lost 0.78 mm² of connected area. This result prompted smooth, so A is a development case for smooth.
* **The follow-up passed.** Before running B we froze smooth. After B we fixed the test for C, D and E. For each of the three, smooth had to improve score without increasing errors or losing connected area. The mean on C–E rose from 69.53 to 75.02. All three separately met the criteria. Snap also passed on those three. Smooth reduced the 95th percentile of adjacent displacement changes versus snap on every window, although snap scored higher on B and C.
* **The remaining cost is material.** Across all five, smooth reduced combined error from 14.38% to 13.39%. Covered but distant positions fell from 54,036 to 48,465 while uncovered positions increased from 19,578 to 20,090. Connected area rose from 962.96 to 976.19 mm² out of 1,139.55 mm² evaluated. **A, D and E still failed**, just as they did before either correction. E alone contributed over half the remaining errors. This is evidence for closer local alignment. It does not show that complete sheet jumps were prevented.
* **A different published pipeline is competitive.** On the same five windows the published GrowPatch + SurfNet variant GF4CmedK averaged 78.04 with 13.07% error and three failures, using [the per-case benchmark scores](../pairs.csv). It has a lower mean error rate than our smooth result. We did not run SurfNet on our local GrowPatch outputs.

**Where a click may still matter.** We also counted the largest contiguous region of failing vertices in each error map after scoring. On C it shrank from 4,594 to 2,359 positions. On E it barely changed, from 17,969 to 17,918. The largest region grew slightly on A, B and D. These [post hoc counts](regions.csv) join horizontal and vertical neighbors. They show how large a residual problem can be even after the overall score improves. They rely on reference geometry and cannot locate a contact for an operator working blind.

## Verify the comparison

Run `python audit.py` here with NumPy and Pillow. It decodes the categorical error maps, counts each error type and distance band and checks the paired changes and acceptance decisions against the tables. No CT or solver download is needed for this consistency check. [Full replay](REPLAY.md) starts from the public scans, meshes and M7 predictions, including instructions to render the registered surfaces with the **same CT cross-section**.

As a second numerical check, [check_direct.py](check_direct.py) searches the full set of valid surface triangles within the same evaluation box, using a different closest-point algorithm. It reproduced the 15 rounded scores and agreed on **all 1,536,000 pass/fail labels**. Six comparisons changed error category between uncovered and distant. These are repeated measurements of the same reference positions. They give no additional physical ground truth. The [run log](runs.csv) includes the registered and refined XYZ hashes. Every independently exported smooth TIFXYZ matched its scored geometry. Wall times reflect different cache states and concurrent jobs, so they should not be used for speed comparisons.

## What the experiment can tell an unwrapper

The five largest single-edge tests in [Mihajlo Nestorović’s benchmark](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9) each start from **12,800 checked vertices** (320 × 40). Each solver gets a 320 × 320 growth mask with the same registration and no intermediate landmarks. The nominal growth is 15.19 mm by 15.19 mm at 47.46 µm pitch. Each extension runs continuously. The five windows share a scroll and related windings. Summed areas count these windows separately. They are not a single stitched sheet or a measure of unique papyrus.

The comparator is VC3D e5707e4, executed through the original benchmark wrapper. It runs on the supplied M7 predictions at level 0 with normal grids, a 20-voxel step, one thread and random seed 0. The wrapper places the result back on the checked strip's grid. It would bridge unreached regions. All five runs reported 100% native coverage before bridging. None used a failed-run fallback. Known vertices stayed byte-identical. Repeating A and E entirely from local files produced byte-identical registered predictions for both, including E where the published score differed most. The published G figures come from an earlier execution. All paired changes below use our own unmodified runs.

**How to read the scores.** Each of the 102,400 reference positions per patch is tested against the fitted surface. More than three native voxels of lateral miss counts as uncovered. A covered point with an absolute normal error at least half that winding's spacing also fails. The benchmark score gives full credit within two voxels, falling linearly to zero at half spacing. A patch fails above 10% combined error. A higher score can coincide with more failed points.

**Connected area** sums physical areas of target quads on the reference mesh. All four corners must pass and each quad must be reachable from the first growth column through passing quads that share an edge. This excludes disconnected islands. The test measures agreement with a registered mesh. It cannot establish physical sheet identity, readable text, the number of corrections or time saved. Adjacent sites are correlated. There are five windows, not 512,000 independent experiments.

## What changed in the surface

Both refiners use just the registered GrowPatch surface, masks and M7. They sample at half-voxel intervals along the normal over ±5 voxels. A single supported run away from the ends can vote for a shift. The median shift over the known strip calibrates the bias. Each proposed edit is capped at two native voxels (18.724 µm) and the approved strip stays fixed. Such a small shift can improve alignment within a sheet. It cannot bring a surface back from a full winding away.

* **Snap** smooths the supported offsets over one registered cell and zeros updates where confidence falls short. This can create a sharp boundary.
* **Smooth** uses a four-cell Gaussian, shrinks the correction where evidence is sparse and fades in from the checked band. Neighbors can now move an abstaining vertex. Inspect those areas before accepting the surface. The p95 change between adjacent displacement vectors is reported in [direct.csv](direct.csv).

## Standalone CT growth

These four runs use level-2 CT at 37.448 µm. GrowPatch has a different input budget, including full-resolution predictions. The task, registration, starting positions and evaluator match. This comparison cannot isolate the effect of the algorithm from the inputs.

| Location | Published G | Pilot | Fixed wide | 3D transport | Wider CT crop |
|---|---:|---:|---:|---:|---:|
| w056 L0 | 79.09 | 26.36 | 25.52 | 42.03 | 43.13 |
| w057 L0 | 79.70 | 19.81 | 56.49 | 73.67 | 73.67 |
| w057 L1 | 90.42 | 34.41 | 31.21 | 30.26 | 35.35 |
| w058 L0 | 73.37 | 23.99 | 45.16 | 59.93 | 66.27 |
| w058 L1 | 57.82 | 15.46 | 27.36 | 16.09 | 16.09 |
| **Mean** | **76.08** | **24.01** | **37.15** | **44.40** | **46.90** |
| **Failed** | **3/5** | **5/5** | **5/5** | **5/5** | **5/5** |
| **Connected mm²** | unavailable | 348.78 | 534.45 | 625.64 | 655.72 |

The pilot reproduces the original scores in [pairs.csv](../pairs.csv). Fixed wide uses a single wider CT filter. [3D transport](transport.py) follows a local structure tensor, rotates the growth direction into the updated tangent plane and adjusts the spacing of adjacent rows. A relaxation step runs only if every requested row finishes. It improved the mean, but lost to pilot on w057 L1 and to fixed wide on both w057 L1 and w058 L1.

The original crop left 55,284 reference sites outside the supported interior, of which 55,191 failed. We then [widened one axis](CROP.md) using only the starting strip. This increased valid outputs from 458,147 to 510,209, reduced errors from 213,460 to 194,286 and added 30.08 mm² of connected reference area. Area increased on three patches and tied on two. The score, failure count and area met the crop study criteria. On w058 L1 the tracker still produced a complete mesh with **73.16%** error. Enlarging the field cannot solve this drift.

![Five extensions scored against the four CT methods. The published GrowPatch numbers appear at left.](errors.svg)

[Full CT scores](ct.csv) · [Original crop check](transport-check.csv) · [Expanded crop check](expanded-check.csv)

## Evidence and limitations

The benchmark results were public throughout. The [original plan](https://github.com/waleed2247/papyrus-ridge-tracer/commit/1b6737d82f34cf397e17086626f8b61eec85fb6f) and [original methods](https://github.com/waleed2247/papyrus-ridge-tracer/commit/41a9494558eb022997cae4edb315dc993ab8c86c) preceded the long-case scoring. Shorter windows were used for development. The failure on A motivated [smooth and the second test](https://github.com/waleed2247/papyrus-ridge-tracer/commit/8732f97f5f55e65ca499037df87123be2680df4f). B was chosen for its strong published baseline and shared grid cache. The [remaining tests](https://github.com/waleed2247/papyrus-ridge-tracer/commit/009729f79ac3cbc97d3c49fcf5793a71538e3807) were fixed after [A and B](first-two.csv). The [crop follow-up](https://github.com/waleed2247/papyrus-ridge-tracer/commit/4f44181acfe76b0a79cf49cdf64eccdedaa1499f) was exploratory. These studies are separate from fibre tracing, hand-fibre contact tests and simulated guide requests on PHerc. 332.

## Credits

Giorgio Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data), PHerc. 139 / ESRF scan 20250728140407. CT, registered meshes, surface predictions and normal grids from Vesuvius Challenge open data. Derived maps show geometric evaluation categories. [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Benchmark and registration by [Mihajlo Nestorović](https://github.com/nestorvfx/RectoLocalScrollSolvers). [VC3D and GrowPatch](https://github.com/ScrollPrize/villa/tree/e5707e413e61fc3e67af6b98ea5bd713fe0110d1) by the Vesuvius Challenge contributors. Papyrus Ridge code is MIT and was developed with OpenAI Codex. Upstream code and data retain their own terms.
