# Growing a checked edge on PHerc. 332

Can neighboring rows of a surface help one another stay on the papyrus? Joint CT estimates the local plane from 3D CT gradients, then solves for small offsets of all 40 rows together. It grows a nominal 1.90 mm from an already checked strip on CPU. No training, numbered tracks or fibre labels are required.

**The simplest change mattered most.** On 74 previously studied extensions, fixing our old tracker to its wide principal mode cut combined errors from 35,221 to 16,667. Joint CT got 17,316. Both failed on 37 cases. Joint CT covered more positions but placed more of them too far from the reference. Keep fixed wide as the first comparison for unassisted use. With one accurate extra point, the two methods sometimes complement one another.

[Run one small example](REPLAY.md) · [Per-case scores](results.csv) · [Prediction hashes](predictions.csv) · [Test one guide](#does-an-extra-point-help) · [All development trials](DEVELOPMENT.md)

![Maps of distant and uncovered positions for the largest gain, median change and largest regression](maps.svg)

## What was measured

We reused the [98 PHerc. 332 cases](../fibers/coverage/rescue/external/RESULTS.md). We tried 21 settings on the first 24 graph cases and locked the method before running it on the other 74. All prior pilot results were public. These are retrospective comparisons. Several references are related or spatially close. The graph patches are machine-generated and two pairs of ATLAS cases share source groups. Do not interpret the results as 98 independent physical checks.

Each prediction keeps its 40 × 40 starting strip exactly and grows 40 more columns. The [upstream scorer](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9) checks 1,600 reference positions per case. A position is uncovered when lateral deviation exceeds three L2 voxels. Among the covered positions we count absolute normal displacement of at least half the default sheet spacing (61.1 µm) as distant. More than 160 combined errors is a failure. A reference can itself follow the wrong sheet.

**The original complete-output test stopped.** On next_4500_005, fixed wide and both new modes left the CT crop. We [specified a fallback](FALLBACK.md) before scoring, substituting the intact pilot on refusal. That patch remained a failure with 1,191 errors. Uncoupled CT also declined next_4500_028. If we charged all 1,600 positions against joint CT on its refusal, its total would be 17,725 and 37 failures. No patch was dropped.

| Method on 74 comparison cases | Uncovered | Distant | Combined / 118,400 | Failed | Better / tied / worse vs pilot |
|---|---:|---:|---:|---:|---:|
| Prior CT pilot | 16,676 | 18,545 | 35,221 | 54 | 0 / 74 / 0 |
| Fixed wide | 6,791 | 9,876 | **16,667** | 37 | 47 / 10 / 17 |
| New 3D direction without row offsets | 6,692 | 12,731 | 19,423 | 37 | 54 / 2 / 18 |
| Joint CT | **4,200** | 13,116 | 17,316 | 37 | 57 / 1 / 16 |

The old pilot chooses one of four modes by predicting the last eight known columns. Fixed wide always uses its fourth mode. Row coupling reduced errors 10.8% versus using the same 3D direction field alone, with the same number of failures. Compared with the pilot, joint CT rescued 20 failures and turned three successes into failures (next_5500_000, next_4500_002 and next_4500_013). On next_4500_028 a sharp local bend remains despite a passing score of 130 errors. Inspect the geometry before using it.

Each entry below gives combined errors / failed patches. The first row is separate from the 74-case comparison.

| Group | Patches | Pilot | Fixed wide | Uncoupled | Joint |
|---|---:|---:|---:|---:|---:|
| Development, graph 5500 | 24 | 6,020 / 12 | 4,134 / 10 | 3,839 / 9 | 2,951 / 6 |
| ATLAS 4500 | 5 | 2,505 / 4 | 1,446 / 3 | 2,109 / 3 | 1,987 / 3 |
| ATLAS 5500 | 5 | 1,705 / 4 | 952 / 2 | 1,590 / 3 | 1,485 / 3 |
| Later graph 5500 | 32 | 14,419 / 22 | 6,095 / 15 | 5,760 / 12 | 5,432 / 14 |
| Later graph 4500 | 32 | 16,592 / 24 | 8,174 / 17 | 9,964 / 19 | 8,412 / 17 |

[A separate test on 43 new windows](effort/README.md) now compares 21 requests with all 43. It includes the failed primary test and a reader for placing real guides on CT.

## Does an extra point help?

For a separate [exploratory experiment](GUIDE_PLAN.md), we simulated one guide taken from reference row 20, column 69. We picked the whole fit nearest the point by point-to-triangle distance. We excluded an 11 × 11 neighborhood around the guide from **every** score. This leaves 109,446 reference positions across the 74 comparison cases. Failures still mean strictly over 10% wrong. None of these guide scores can be compared directly with the full-grid table.

| Method on the reduced grid | Combined errors | Failures |
|---|---:|---:|
| Fixed wide, no guide | 15,111 | 36 |
| Joint CT, no guide | 15,624 | 37 |
| Exact guide, choose wide or pilot | 15,459 | 36 |
| Exact guide, choose wide, joint or pilot | **14,053** | **33** |
| Three choices, guide shifted −3 voxels along the reference normal | 14,207 | 34 |
| Three choices, guide shifted +3 voxels | 15,548 | 39 |

With the exact guide, adding joint CT to the two-choice selector reduced errors 9.1% and rescued three failures. Against fixed wide alone, the three-way choice improved 21 cases, tied 37 and worsened 16. The two ATLAS groups had **more** errors than fixed wide (2,322 vs 2,118). The net gain came from the later graph sets. Moving the guide about 29 µm in one direction reversed the aggregate benefit. The reference supplies the guide here. We have no human-placement data or timing evidence.

[All guide distances and decisions](guides.csv) · [Recompute every group, including development](guide_report.py)

## The same cross-section and CT on each surface

The [original plan](PLAN.md) fixed the example selection. The first eight visible columns are part of the approved seed. The XY slice runs through the median seed-edge height and may miss a defect elsewhere. The maps above cover all reference positions. These small, coarse CT views cannot demonstrate readable fibres over a large area.

### Largest gain, next_4500_029

The pilot leaves the bend. Joint CT follows it much more closely. Combined errors fall from 1,089 to 46. Fixed wide has 113.

![Paired CT views of the largest gain](next_4500_029.svg)

### Median change, next_4500_004

Errors fall from 589 to 486. All three methods fail. Fixed wide has 456.

![Paired CT views of the median example](next_4500_004.svg)

### Largest regression, next_5500_003

Errors rise from 225 to 1,016. Fixed wide has 336. A single XY section hides much of this difference.

![Paired CT views of the largest loss](next_5500_003.svg)

## Scope and provenance

The candidate [freeze](https://github.com/waleed2247/papyrus-ridge-tracer/commit/4dc6c46f9a8863c0566d752c1d6d0736bed1289c), [fallback decision](https://github.com/waleed2247/papyrus-ridge-tracer/commit/f63b7d59a1435ba721a4569b8d3b14f4af77ce1e) and [first scores plus guide plan](https://github.com/waleed2247/papyrus-ridge-tracer/commit/d169f9140566fb0de4158ddcf83777e8e282cc8b) are separate. The solver produced identical coordinate hashes on a fresh build of the five case groups from cached source files. We also compared all 392 full-grid scores with a second local point-to-triangle implementation. This is an internal numerical check. Independent testing, a production GrowPatch comparison on the same inputs, physical sheet verification and a larger continuous surface are still needed. The PHerc. 139 blind study is separate.

Developed with OpenAI Codex. Data and annotated CT images are subject to the [original terms and credits](REPLAY.md#attribution), including the Vesuvius Challenge dataset and ATLAS-30K.
