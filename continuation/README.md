# Where a papyrus surface leaves its reference

**New comparison.** [Five continuous 15.2 mm GrowPatch runs](production/README.md) compare the registered VC3D outputs, two bounded corrections and a CT-only tracker. All five windows come from the 28 below. These results should not be counted as additional locations.

A short extension can look convincing even when the same tracker fails a few millimetres later. We adapted Papyrus Ridge to the oblique edges in [Mihajlo Nestorović’s PHerc. 139 benchmark](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). We used every single-edge extension, then compared the resulting surfaces with a second unrolling and tested what OneSheet retained.

**Use this as a diagnostic.** GrowPatch and GrowPatch followed by SurfNet substantially outscored our experimental CT tracker. Our strongest result here is a reproducible way to inspect how a fit deteriorates as it grows. The scripts can score another operator's registered TIFXYZ surface on the same grid.

[Run the experiment](RUN.md) · [Input and scoring checks](BENCHMARK.md) · [All scores](pairs.csv) · [Compare a returned surface](RUN.md#exchange-one-prediction)

[OneSheet v0.20.0 independently rebuilt these 28 extensions](ONESHEET.md#external-reuse-in-onesheet-v0200) and tested a winding check on them. Both screens stopped 14 of the same patches. Their combined review queue included all 20 benchmark failures and four successes. One failure was routed to review for lack of tracks.

## Follow a single failure

![CT in one plane. The gold track follows the reference near the approved edge, then gradually separates.](plate.png)

We deliberately chose a bad slice of the lowest-scoring 1.9 mm trial. The white dot marks the end of the known strip. The prediction in gold gradually departs from the reference in teal. At least two explanations remain possible. The fit might leave the sheet, or the reference and tracking conventions may differ. We cannot determine physical sheet identity from this section alone.

The official geometric test marked 10.62% of this patch wrong or uncovered. [OneSheet](ONESHEET.md) retained all 119 eligible quads of the coarser trace, including the starting band. Of 1,600 target cells, [a second turn mesh](TURNS.md) could assign 1,520 targets confidently. Of those, 929 proposed cells agreed, four differed and 587 remained unresolved. These checks ask different questions. A retention percentage cannot serve as a certificate of sheet identity.

[Slice coordinates, selection and rendering](FIGURES.md) · [OneSheet comparison on all 28 cases](ONESHEET_RESULTS.md)

**Did the fibers catch it?** In a [separate follow-up on this same patch](fibers/README.md), only two linked paths passed the main edge check. Neither reached the pictured slice. One warned elsewhere at the same step on both the proposed and reference surfaces.

## Compare the same starting conditions

Each cell below gives mean benchmark points out of 100 and the number of failures in parentheses. More than 10% wrong or uncovered counts as a failure. Each case has equal weight.

| Growth distance | Cases | Our CPU tracker | GrowPatch, published | GrowPatch → SurfNet, published |
|---|---:|---:|---:|---:|
| 1.9 mm | 9 | 82.05 (1) | 86.22 (0) | 85.27 (0) |
| 3.8 mm | 4 | 58.06 (4) | 80.94 (1) | 82.64 (1) |
| 7.6 mm | 10 | 47.17 (10) | 81.07 (3) | 82.75 (2) |
| 15.2 mm | 5 | 24.01 (5) | 76.08 (3) | 78.04 (3) |
| **All extensions** | **28** | **55.80 (20)** | **81.82 (7)** | **82.70 (6)** |

The 28 trials cover 24 distinct target grids at 11 locations on four windings. Four pairs reuse a target with different approved widths. The other 52 of 80 cases involve other layouts. This test uses no fiber inputs. It cannot establish an effect of fibers on production unwrapping.

We scored our predictions with the unmodified upstream evaluator on CPU. We matched GrowPatch and SurfNet by exact case ID in the [published tables](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/docs/results). We did not run their production pipelines or obtain their per-case XYZ outputs. They can use additional fields and models. The [six comparators](summary.md) provide a performance comparison, without attributing the difference to any single algorithmic choice.

## How the same five continuous patches deteriorate

The large cases each cover a continuous square of about 15.2 × 15.2 mm, or 2.31 cm² nominally. They are separate tests with no intervening restarts. This is still far short of an end-to-end scroll unwrapping.

| Winding and location | Our score | Wrong or uncovered | GrowPatch, published | GrowPatch → SurfNet, published |
|---|---:|---:|---:|---:|
| 056, L0 | 26.36 | 60.86% | 79.09 | 79.07 |
| 057, L0 | 19.81 | 74.20% | 79.70 | 80.35 |
| 057, L1 | 34.41 | 54.61% | 90.42 | 93.86 |
| 058, L0 | 23.99 | 65.90% | 73.37 | 76.50 |
| 058, L1 | 15.46 | 78.64% | 57.82 | 60.40 |

![CT resliced on the reference and the local predictions for all five longest trials. Navy denotes missing samples.](long_plate.png)

We divided each run into eight successive strips and asked [Andreas Hadjinicolaou's separate reconstruction](https://github.com/AndreasHad04/pherc139-unrolled/tree/4474a2ef239bfb6dd4ae689ea37e5498a93306d0) which turn the reference and proposed coordinates occupy. Both reconstructions derive from the same scan. We excluded doubtful reference regions from confident assignments and retained unresolved outcomes explicitly.

![Within the same five extensions, the share of clear targets with a same-turn prediction falls from 71.4% to 0.5%.](distance.svg)

The first strip had 38,430 agreements out of 53,798 clear targets. The last had 261 out of 52,480. On **every** run the last strip had lower agreement than the first. The last strip also had 44,412 unresolved proposals among the clear targets. Of all 64,000 final-strip sites, 29,158 lacked a valid prediction altogether. That missing coverage explains part of the decline. The different-turn percentage alone can fall when the tracker becomes impossible to locate.

[All 40 strips](distance.csv) · [Assignment rules and uncertainty](TURNS.md) · [All 808,000 targets and 12–15 voxel spacing subset](TURN_RESULTS.md)

## Does finer CT fix short runs?

| Setting on the same 13 small cases | Mean points | Failures |
|---|---:|---:|
| Original level one | 74.67 | 5 |
| [Native CT, unchanged pixel widths and two integration steps](native/summary.md) | 65.68 | 10 |
| [Native CT, matched physical smoothing and three integration steps](matched/summary.md) | 74.19 | 5 |

Both native runs use 9.362 µm voxels. The first changes several settings at once. The matched run improved only two individual scores over level one, and the same five cases failed. This exploratory test does not settle what better use of high-resolution CT could achieve on longer runs.

## A test worth doing next

Choose a new contact before seeing either output. Save a common approved band. Have an operator extend it normally and mark the first place they would stop or repair it. Compare against a fixed tracker and a warning rule using the same area, including any missing coverage. Record early warnings, false stops, time spent editing and consecutive usable distance. Keep disagreements unresolved until additional evidence can settle them. Independent operator testing is still outstanding.

[Methods and reproduction](RUN.md) · [Credits and license for scan-derived figures](FIGURES.md) · [Papyrus Ridge](../README.md)
