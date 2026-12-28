# Papyrus Ridge

**[Check a boundary before repair](trials/PHerc814/boundary/)** · [Interactive CT inspector](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/boundary/PHerc814-Boundary-Inspector.html) · [External review](trials/PHerc814/boundary/OBSERVATIONS.md) · [Paired benchmark](trials/PHerc814/paired/)

On 16 new PHerc. 814 windows, 290 of 320 assessable warnings coincided with intensity troughs in a second scan. The check missed 179 troughs. Use it to choose where to inspect the mesh before filling a gap. Save the HTML and open it locally.

**New CT comparisons** · [PHerc. 139 — 100 red markers and seven CT examples](trials/PHerc139.md) · [PHerc. 814 — CT Mend gap 25 in three orientations](trials/CT-Mend.md)

## Repair a small region on an existing surface

**[Visual brief · 3-page PDF](continuation/patch_fill/Papyrus-Ridge-Brief.pdf)** · **[Launch Surface Studio](continuation/patch_fill/README.md#surface-studio)** · [Real gap and 11 refusals](continuation/patch_fill/FIELD.md) · [Report a field test](continuation/patch_fill/FIELD.md#independent-field-reports-wanted)

Try the offline Paris 4 example. Studio fills one missing point while preserving all 120 existing coordinates in the window. [Download the interactive CT comparison](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/patch_fill/real-gap.html) and open it locally. This is an unverified proposal.

[![Surface Studio showing a real Paris 4 gap](continuation/patch_fill/studio.png)](continuation/patch_fill/README.md#surface-studio)

**[Try a TIFXYZ repair](continuation/patch_fill/README.md#try-a-proposal)** · [Six CT comparisons, including both largest losses](continuation/patch_fill/README.md#where-the-mesh-score-fails) · [Frozen study](continuation/patch_fill/PLAN.md)

When you can verify two intact rings around a suspect region, Papyrus Ridge proposes a 7 × 7 replacement. Inspect it in CT and choose whether to save a new full surface. The original stays untouched.

On 10,539 withheld regions from two scrolls, 7,468 matched the reference within 38 µm at every hidden vertex, compared with 1,470 for Volume Cartographer’s optional inpainting kernel. **226 regions lost a passing result.** Reference meshes sometimes depart from visible papyrus. This measures reconstruction of withheld geometry. Recovery of real defects, writing-face alignment and operator time remain open.

## Guided tracing on PHerc. 332

**[Try the offline CT line editor](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/bridge332/PHerc332-Editor.html)** · [Edit your own guides](continuation/bridge332/PILOT.md) · [Internal review and visual controls](continuation/bridge332/REVIEW.md)

Download the HTML and open it in a browser. Inspect a PHerc. 332 section, place points on the sheet and export a corrected native XYZ line. The [timed study](continuation/bridge332/CLOCK.md) measures whether different starting suggestions change the rate of reference-matching line work.

**[Try three real CT comparisons](continuation/bridge332/README.md#run-it)** · [Reproduce the guide-point test](continuation/bridge332/REPLAY.md) · [All 102 windows](continuation/bridge332/finalbudget.csv)

On short stretches, following CT after every small correction can add work. We tested switching to straight interpolation below 0.324 mm. On a further 102 windows from the same 51 reference lines, the rule needed 163 simulated additional points against 191 with CT throughout and 224 with straight lines throughout. Including all initial anchors, that is 4.0% and 8.3% fewer points. This assumes perfect error detection and anchor placement. A productivity gain has yet to be established.

[See the failures and the separate TIFXYZ experiment](continuation/bridge332/README.md#where-two-points-failed). With just two endpoints the surface tracer passed 14/153 windows. Keep a human in the loop.

## Existing GrowPatch surfaces

**[Start here for ordinary VC3D GrowPatch TIFXYZ](continuation/production/local/native/README.md)** · [Results on 88 additional PHerc. 332 patches](continuation/production/local/native/confirmation88/summary.csv) · [Reproduce both tests](continuation/production/local/native/REPLAY.md)

The CPU tool proposes small corrections to a GrowPatch surface next to an edge you have checked. It writes a separate TIFXYZ for inspection in VC3D and leaves the original intact. The default uses the public M7 surface prediction. It needs no benchmark masks.

**What changed in the [second comparison](continuation/production/local/native/CONFIRM.md)?** The tool proposed edits on all 88 short PHerc. 332 extensions. Compared with raw GrowPatch, 15 had fewer reference errors, 69 tied and four got worse. Across 140,800 sampled positions, errors fell from 6,021 to 5,829 (4.28% to 4.14%). Connected reference area rose by 0.444 mm² over a baseline of 287.080 mm². One failed window passed and none newly failed.

**What would make this useful to an unwrapper?** We still need to measure how much independently checked papyrus a person can finish per minute with and without these suggestions, including time spent rejecting edits. The current comparisons measure agreement with reference meshes. They cannot establish physical sheet identity or time saved.

**CT caution.** On the first 53 short native runs, the additional CT repair harmed both cases it changed, adding 657 errors over smoothing. It is off by default on native grids. The long PHerc. 139 results below used a different, registered grid. Keep those conclusions separate.

**[Selective review on continuous PHerc. 139 extensions](continuation/production/local/selective/README.md)** · [Three matched strips with Udeme Ekanem’s tiled blend](continuation/production/local/selective/results/strip.csv) · [Timed review protocol](continuation/production/local/selective/CLOCK.md)

On eight previously studied registered extensions, limiting edits to 128 of 512 blocks gained 6.75 mm² of connected reference area over GrowPatch. Full smoothing gained 17.04 mm² with 510 blocks changed. On the three narrow strips the selective method tied GrowPatch and missed the predeclared three-way goal. The blend had fewer errors on two strips, with a larger loss on the third. Human productivity remains unmeasured.

**[Review a branch in PHerc. 139](continuation/contact139/branch_review/README.md).** [Pray Apostel’s OneSheet](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/docs/unwrapping.md#forty-walks-that-anonymouscat-drew) independently replayed our 40 walks and led 10–6 at 2 mm. On a separate 100-site public test, a frozen CT review queue surfaced 5 of 8 OneSheet endpoint errors in 20 checks, versus 4 for the best simple comparison. Nine extra suggestions at abstentions included eight matches and one miss against the fibre key. [Build the offline viewer](continuation/contact139/branch_review/REPLAY.md) or [measure review time](continuation/contact139/branch_review/TRIAL.md). Human time savings remain unmeasured.

**[Independent CT review of twelve single-point patches](continuation/contact139/README.md).** [AndreasHad](https://github.com/AndreasHad04/) deliberately picked contacts where his own [VOLUTA PHerc. 139 v1.1](https://github.com/AndreasHad04/pherc139-unrolled) turns lost a hand-traced fibre. See his [interactive viewer](https://andreashad04.github.io/pherc139/) and [viewer repository](https://github.com/AndreasHad04/pherc139). Our frozen CT fit held to 2 mm on **2/12** starts. On two others, the first distance warning came about 0.4 mm before the visible move to a neighbouring sheet. This separate experiment tests where to inspect a contact. It does not measure GrowPatch correction speed.

**[CT contact recovery](continuation/contact139/recovery/README.md).** On 20 fresh registered fibre walks the automatic method gained two 2 mm passes and lost two. On a separate 20, a simulated guide at 1.5 mm produced no passes. Both methods remain experimental. [Reproduce both comparisons from public data](continuation/contact139/recovery/PUBLIC.md).

## Registered PHerc. 139 experiment

**Find and repair local disagreements near a checked papyrus edge.** This CPU experiment starts from a registered VC3D GrowPatch surface, aligns it to the public M7 prediction, then uses two CT traces to propose a local correction. The checked strip stays fixed. The operator gets separate TIFXYZ candidates, a displacement map and an audit record. Inspect both results on CT before accepting a change.

[Try it on PHerc. 139](continuation/production/local/OPERATOR.md) · [All eight comparisons and limitations](continuation/production/local/README.md) · [Reproduce the runs](continuation/production/local/REPLAY.md)

## Start with one PHerc. 139 run

Use Python 3.12 and a [registered GrowPatch run](continuation/production/REPLAY.md#start-with-a-registered-growpatch-surface) for scan 20250728140407. RUN must contain `surface/` in level 0 XYZ, `known.png` and `area.png`. This repair requires a checked 320 × 40 strip on the left and a 320 × 320 extension at 47.46 µm grid spacing. Keep `report.json` if available. The command downloads required public M7 and CT chunks by index. Use a fresh output directory. No GPU, reference positions or manual guides are required.

```sh
python -m pip install -r continuation/production/requirements.txt
python continuation/production/local/try_run.py "$RUN" ./review ./cache --download
```

Open `review/candidate/shift_vox.tif` to see where the local step changed the smoothed result. Compare `review/smooth/surface.tifxyz` and `review/candidate/surface.tifxyz` with the original. The local step can move a vertex by up to about 26 voxels. It may leave the smoothed result unchanged.

**What did the local step add?** Beyond smoothing, the edit gained 3.55 mm² of connected reference area on five familiar 15.2 mm extensions and 1.12 mm² on three further placements. Three surfaces changed, five stayed as smoothed. The step fixed 2,063 sites and damaged 45. All gains were near the start. Three full patches still failed. These are related regions on one scan. Human time savings and physical sheet identity remain unverified.

![Both edited windows in the original five, including newly damaged sites](continuation/production/local/changes.svg)

**Check results without downloading a scan** with `python continuation/production/local/check.py` after installing the dependencies. If you try this on a registered run, please report whether you kept the change, reverted it or could not use the input format. [Open an issue](https://github.com/waleed2247/papyrus-ridge-tracer/issues/new) without sharing private scans or coordinates.

## M7 smoothing on two scans

The smaller M7-only correction is available separately. It limits edits to two voxels and supports more grid sizes.

[PHerc. 139 long extensions](continuation/production/README.md) · [PHerc. 332 transfer and failure cases](continuation/production/transfer/README.md) · [Where to put a guide](continuation/production/transfer/divergence/README.md)

### Run one registered surface

From this checkout in a Python 3.12 environment, set `RUN` to a registered [RectoLocalScrollSolvers GrowPatch run](continuation/production/REPLAY.md#start-with-a-registered-growpatch-surface). Choose `139` for scan 20250728140407 in L0 coordinates or `332` for scan 20251211183505 in L2 coordinates. Confirm the scan yourself if its metadata is absent.

```sh
python -m pip install -r continuation/production/requirements.txt
python continuation/production/apply.py "$RUN" ./candidate --scan 332 --download ./m7-cache
```

* The run needs `surface/` with float32 x, y and z TIFFs and `meta.json`, plus aligned `known.png` and `area.png` binary masks. Use a filled rectangle with 16–512 rows and columns, at least eight checked columns on the left, 47.46 µm grid spacing and −1 padding. The raw solver grid needs the wrapper's registration first. Preserve `report.json` if present so failed or entirely bridged inputs can be rejected.
* The command downloads only the required M7 chunks. For a local copy replace `--download ./m7-cache` with `--level /path/to/m7.zarr/0`. No GPU, reference mesh or local GrowPatch executable is needed for this step.
* Inspect `candidate/surface.tifxyz/` alongside the original. `candidate/audit.json` records input and output hashes, M7 source hashes, calibration and displacement. Choose a new output directory each time. Our first 40 × 40 PHerc. 332 extension took 26 seconds from an empty cache and 0.33 seconds locally. The five 320 × 320 PHerc. 139 edits took 6.6–13.1 seconds locally, excluding solver time. Hardware, cache and network matter.

### What did M7 smoothing alone improve?

Paired local runs against public references. Each row compares the same registered GrowPatch result before and after one smooth pass, with no guide. An error is an uncovered or out-of-tolerance reference position. A patch fails when more than 10% of its growth positions are errors.

| Surface set | Growth width | Mean score ↑ | Errors ↓ | Failed patches ↓ | Connected area gained |
|---|---:|---:|---:|---:|---:|
| [139 · 5 continuous windows](continuation/production/direct.csv) | 15.2 mm | 75.53 → 80.01 | 73,614 → 68,555 | 3 → 3 | 13.23 mm² |
| [332 · 10 ATLAS windows](continuation/production/transfer/paired.csv) | 1.9 mm | 75.90 → 80.84 | 1,244 → 986 | 2 → 0 | 0.781 mm² |
| [332 · 43 graph windows](continuation/production/transfer/paired.csv) | 1.9 mm | 94.93 → 95.59 | 2,193 → 2,085 | 3 → 2 | 0.259 mm² |

PHerc. 139 includes a development example. The published GrowPatch mean there was 76.08. Our comparison uses our own matched reruns. We fixed the [PHerc. 332 plan](continuation/production/transfer/PLAN.md) before running the two methods on those previously studied windows. Five lost connected area. These totals measure agreement with meshes that can themselves be wrong. They do not establish physical sheet identity, unique area recovered or human time saved.

**Check the numbers without a scan** using `python continuation/production/transfer/audit332.py`. To examine one example in the underlying CT, follow the [matched cross-section replay](continuation/production/transfer/ATLAS_VIEW.md).

**Outside use.** OneSheet [rebuilt 28 earlier extensions](https://github.com/praysimanjuntak/onesheet/blob/e893ecf259fba352053b045a3a8f69fdd7a836f5/docs/unwrapping.md#L90-L110) and [checked 18,960 vertices on 52 related patches](https://github.com/praysimanjuntak/onesheet/commit/2d9185adbdd8f0733e2e926b2edc918fce7aedef). An independent test of this GrowPatch edit is still needed. An especially useful report would state the scan, starting strip size, number of edits accepted or reverted, and correction time with and without refinement.

## Growing a checked strip on PHerc. 332

[Run a CPU example from CT to TIFXYZ](continuation/joint/REPLAY.md) · [Inspect the 98 cases, including regressions](continuation/joint/README.md) · [Try one extra guide](continuation/joint/README.md#does-an-extra-point-help)

On 74 comparison cases, a fixed wide setting and a new joint fit each failed on **37 of 74** extensions, down from 54 with our original automatic mode. Fixed wide had fewer total errors. Joint CT covered more positions and helped a three-way selector when given a precise simulated guide. A three-voxel guide error in one direction reversed the gain. This retrospective test compares geometry against published meshes. It includes a pilot fallback on crop exit. The other 24 cases were used for development.

![A bend on PHerc. 332 where joint growth follows the reference more closely. This is the largest improvement, with median and worst cases in the report.](continuation/joint/next_4500_029.svg)

### Where would one more point help?

[See the 43 new windows and reproduce the offline reader](continuation/joint/effort/README.md). We froze the order before scoring. The primary rule lost 0.20 mm² of connected reference area with 21 simulated guide requests. Choosing the closest fit without a margin gained **1.72 mm²** and reduced failures from **15 to 11**. Five patches lost area. Guiding all 43 still did better overall. A human reader can now place or decline points on CT without seeing the proposed surfaces, then export the selected meshes. We have no measured human time savings yet.

## How far can we trust a growing patch?

[Inspect a failure on PHerc. 139](continuation/README.md) · [Map fiber support on 28 extensions](continuation/fibers/coverage/README.md) · [Reproduce the tests](continuation/RUN.md) · [Score a TIFXYZ extension](continuation/RUN.md#exchange-one-prediction)

![The same CT slice before and after overlaying the gold prediction and teal reference. The prediction gradually leaves the reference.](continuation/plate.png)

Our oblique CT tracker lost to the published GrowPatch result on 24 of 28 matched extensions. It scored **55.80 against 81.82**, with 20 failures against seven. In the example above, OneSheet retained 100% of eligible quads even though the extension drifted. Retention and distance from a reference answer different questions.

[Five continuous 15.2 mm runs](continuation/README.md#how-the-same-five-continuous-patches-deteriorate) show how the failure develops. We also measured agreement with a [second reconstruction](continuation/TURNS.md), including ambiguous and missing positions. We have no independent operator trial or physical confirmation of which sheet each prediction follows.

## Can the starting band improve short extensions?

We tested four CT trackers on a small part of a known surface. Each predicts the end of a 24-row band from its first row. The one that comes closest gets the next 200 rows. This uses the starting band and CT alone. It requires no trained weights or fiber mask.

| Public scan | Paired extensions | Positions closer to a competing surface, original → selected | Mean depth error, voxels |
|---|---:|---:|---:|
| Scroll 5 | 97 | 42.29% → 22.92% | 13.92 → 6.86 |
| Scroll 3 | 201 | 14.60% → 12.64% | 12.55 → 11.63 |

Both measures improved on all eight cubes with eligible patches. The hit count improved in 192 individual extensions, tied in 52 and worsened in 54. A hit requires a competing mesh within seven voxels and at least two closer than the intended surface, scored where the competing layers are separable. The comparator is our own narrow regression tracker. These are local mesh comparisons on previously examined data. Physical sheet identity, production performance and readable area remain unverified.

A [stricter selection rule](strips/CHOICE_GUARD.md) reduced the 54 regressions to 19, sacrificed 95 improvements and retained the worst failure. We kept the original selection rule. Always inspect the alternatives before using a patch.

[How selection works](strips/CHOICE.md) · [All four methods and failures by cube](strips/CHOICE_RESULTS.md) · [Run on your patch](strips/EXTEND.md)

![Real Scroll 5 CT surface samples and matching XY sections, comparing narrow support, wide support and wide support with fiber offsets.](strips/wide_figure.png)

This [illustrative +X section](strips/WIDE_FIGURE.md) has unusually good absolute results. The band chose wide principal direction. On this patch both wide fits avoided scored hits while retaining several voxels of error. [See examples where fiber guidance helps and hurts](strips/PATCH_FIGURE.md).

### Reproduce a Scroll 5 patch

With Python 3.12 from the repository root, download about 181 MB of public data and export four 224 × 224 TIFXYZ surfaces and CT reslices. The offline checker evaluates the saved coordinates and images. Use a fresh output directory. This example grows the same patch along +Z.

```sh
python -m pip install -r requirements.txt Pillow==13.0.0
python strips/extend.py demo ../s5-patch --cache ../patch-data
python strips/check_demo.py ../s5-patch --cache ../patch-data
```

### What do fibers add?

On the [97 Scroll 5 extensions](strips/PATCHES.md), adding refined fiber offsets to the original tracker lowered competitor hits from 42.29% to 39.19%. Continuing the starting tangent at the same cue locations gave 38.38%. With the [wide principal-direction tracker](strips/WIDE_RESULTS.md) the corresponding rates were 22.69%, 21.83% and 21.00%. [Scroll 3](strips/TRANSFER.md) showed little additional benefit. We keep the fiber cues optional. [Short strip trials](strips/STRIPS.md) and [synthetic tests](SHEETS.md) document introduced jumps as well as corrections.

We also tested [returning to CT when the two fits disagree](strips/WARNING.md). With wide CT this avoided 21 regressions, missed ten and gave up 33 improvements. We recommend reviewing the conflicting fits together.

## Find a short fiber to review

On 15 cubes outside development, searching shorter parts of a predicted fiber raised strict annotation matches from **227 to 335 of 735** at up to 50 suggestions per cube. Every cube improved. Average span fell from 116.0 to 52.8 voxels and the summed arc length of strict hits fell from 22,738 to 18,255 voxels. Keep whole paths for longer continuations.

On two difficult Scroll 5 cubes, the original 7 strict matches in 85 slots rose to 15 with short windows and 20 with a third detection axis. On three larger Scroll 5 cubes the corresponding counts were 13, 27 and 24 in 150. On those larger cubes the summed arc of passing paths fell from 1,720 to 1,458 voxels with shorter windows and to 1,303 with three axes. Native detection remains the default. See the [distributions, matched controls and per-path data](review/LENGTHS.md). Summed length can include overlaps.

[Run on your own crop](review/LOCAL_WINDOWS.md) · [Length controls](review/WINDOWS.md) · [Scroll 5 diagnosis](review/SCROLL5.md) · [Three-axis comparison](AXIS_WINDOWS.md)

## Rank whole paths

**Which ten paths should an annotator open first?** On eight public Scroll 3 cubes, ranking by local mask and CT profiles raised strict annotation matches from **33 to 52 out of 80**. It improved the count on each of the eight cubes. An exploratory refinement of the same selected paths raised it to **58 of 80**. On two held-out Scroll 5 cubes the counts were **3, 3 and 4 of 20**. The gains on Scroll 3 did not transfer reliably.

## Try a real gap on Scroll 5

From the repository root with Python 3.12, run these commands. The demo fetches about 17 MB of public data, verifies it and builds an offline page. Open `../review-demo/index.html` in a browser. Use a new directory each time.

```sh
python -m pip install -r requirements.txt
python bridge_review.py demo ../review-demo --cache ../ct
```

[Inspect and accept or reject joins](BRIDGES.md) · [Rank paths for WEBKNOSSOS or VC3D](review/PRIORITY.md) · [Use your own Zarr crop](ZARR.md)

![An offline Scroll 5 view shows the real CT and an isolated join proposal at the same location, before a decision.](review/bridge_example.png)

The gap viewer tests a different decision from ranking paths. It asks whether two existing IDs should be joined. Only explicitly accepted bridges are drawn on rebuild. The gold overlay shows a proposal in isolation. A candidate can cross between nearby fibers. [See the annotation-based simulation and its limitations](SIMULATION.md).

## What the ranking changes

Each reviewed path must span at least 50 voxels. A strict match requires both endpoints and at least 90% of samples to lie within two voxels of the same uniquely nearest hand-traced fiber. The queue allows one path per predicted ID. Training used six public development cubes from Scrolls 1 and 5. The following groups were outside that set.

| First ten per cube | Geometry | Learned mask | Mask + CT | Same CT choices, refined |
|---|---:|---:|---:|---:|
| Scroll 3 held-out 512³ | 33/80 | 43/80 | 52/80 | 58/80 |
| Scroll 5 held-out 256³ | 3/20 | 2/20 | 3/20 | 4/20 |
| Scroll 5 cross-scroll 512³ | 2/30 | 4/30 | 3/30 | 4/30 |
| Scroll 1 follow-up 256³ | 1/20 | 1/20 | 0/20 | 0/20 |

With fifty suggestions per Scroll 3 cube, the counts were 141, 173, 195 and 203 out of 400. The CT ranker also selected longer paths on average than the original geometry queue. At the wider four-voxel tolerance and this larger budget the learned mask alone did better than the CT ranker, 337 versus 330.

The refinement updates fractional coordinates without changing connectivity or moving any node to a different rounded voxel. On **all 13,948 eligible paths** outside development, strict matches rose from 1,339 to 1,647. The change comprised 454 gains and 146 losses. Holding sample counts fixed gave 1,645 matches. Most paths still failed this stringent test. The metric measures proximity to annotations, with no demonstrated effect on reading, winding assignment or human review time.

[Training, controls and per-cube results](review/PRIORITY.md) · [Subvoxel method and sensitivity checks](review/CENTERS.md) · [Scan alignment and credits](CT_DATA.md)

![Two oblique CT views show how a subvoxel change can gain a match on Scroll 5 or lose one on Scroll 3.](center_plate.png)

[Recreate the two selected cases](CENTER_PLATE.md). The circle marks the two-voxel tolerance around one reference sample. The examples illustrate how small changes near the cutoff can change a path's classification.

## Separating touching fibers and repairing gaps

The original [Repair](REPAIR.md) predictor improved both ScrollGT run-length scores over connected components on 18 of 21 public cubes, including 7 of the 10 held out of the mask model’s training. It inferred extra foreground. Ridge v2.1 preserves the mask exactly and favors separation at a cost in continuity. The new [Guarded comparison](GUARDED.md) added 64.4% fewer voxels than Repair and raised voxel precision on every cube, but reduced raw run length on 18 and increased total merge events. We retain Repair for continuity and offer Guarded for examining individual proposals.

![Oblique sections on two scrolls compare CT, original mask, inferred voxels and expert traces.](compare_ct.png)

A proposed Repair bridge follows hand-traced fiber 442 in Scroll 3. In Scroll 1 a proposal runs between two annotated fibers. [Projection method, 3D distance checks and reproduction](PLATES.md).

All scores here are local. [Independent verification of v2.1 was requested](https://github.com/jonmarrs/scrollgt/issues/22). The [v2.1.0 release](https://github.com/waleed2247/papyrus-ridge-tracer/releases/tag/v2.1.0), its predictors and all original scorecards remain unchanged. The ranking and subvoxel counts are separate from the leaderboard.

![Actual 2D section of three results on a constructed 3D input. A contact merges two synthetic strands under connected components. Ridge separates the strands. Repair fills a short gap and marks inferred volume in gold.](example.svg)

Run `python example.py` to regenerate the figure from the algorithms.

## Run the original mask-only methods

Use Python 3.12. Set `GT` to the [pinned ScrollGT checkout](https://github.com/jonmarrs/scrollgt/tree/cd496a298e277aeabfc3ede83304f8df869ecc76). Use fresh output paths.

```sh
python -m pip install -r requirements.txt
cube="$GT/data/fibers_s5_13497_01497_02497_256"
python trace_mask.py "$cube/mask.npz" outputs/ridge-example
python trace_mask.py "$cube/mask.npz" outputs/repair-example --mode repair
python review/demo.py synthetic-review.html
```

The last command works without ScrollGT. Open the resulting page locally and look around the midpoint. A simulated third strand is absent from the input mask. The viewer shows intensity and labels in three planes at 17 positions along a proposed path.

| Output | Use | What to inspect |
|---|---|---|
| [Ridge v2.1](METHOD.md) | Keep the supplied foreground and propose distinct strands | Look for fragmentation, unresolved contacts and reused IDs across gaps |
| [Repair](REPAIR.md) | Test a reconstruction that separates thin contacts and fills aligned gaps | Inspect the added voxels and any newly joined IDs against CT |
| [Review paths](review/GEOMETRY.md) | Start with a small set of Ridge paths for manual inspection | Check every path in the original frame before using it |

Each output contains ZYX int32 `labels.npy`, with zero background and cube-local instance IDs. Ridge writes `unresolved.npz`. Repair writes `added.npz`. Both NPZ files contain `shape` and C-order `packed` bits as in the original mask. An absent flag does not certify a correct assignment.

## Original benchmark results

[Every scorecard and split](RESULTS.md) · [Reproduction instructions](REPRODUCE.md) · [Per-cube comparison](scores/comparison.csv) · [Source and input hashes](manifest.json)

Repair lowered voxel precision on all 21 cubes. Ridge v2.1 beat Loomline on penalized ERL in 18 cases and on raw ERL in three. Ridge recorded fewer merge events on 20 cubes but more splits on 20.

The two ScrollGT v3 measures below are raw and merge-penalized expected run length (ERL), in voxels at tolerance two. Long uninterrupted assignments raise raw ERL. The penalty removes credit for IDs touching multiple reference fibers. No size classes are averaged together.

![Five methods on all 21 benchmark cubes, with separate raw and penalized ERLs by split and cube size.](benchmark.svg)

The [Villa scan-context rows](scores/villa_context.csv) are from the [published ScrollGT comparison](https://github.com/jonmarrs/scrollgt/blob/cd496a298e277aeabfc3ede83304f8df869ecc76/baselines/BASELINES.md). Villa uses its own predicted centerlines and 128 additional voxels of scan context. Its foreground coverage differs. These are published numbers, without a new Villa run. Regenerate the chart with `python figure.py > benchmark.svg`.

### Scroll 3 held out, eight 512³ cubes

| Method | Raw ERL | Penalized ERL | What changed |
|---|---:|---:|---|
| Connected components | 198.64 | 15.39 | Original 26-neighbor floor |
| Repair | 202.32 | 19.03 | Added 2.88% foreground across these cubes |
| Ridge v2.1 | 121.73 | 68.78 | Same mask |
| [Loomline](https://github.com/a88132100/papyrus-loomline/tree/9a518a54b516c4d4e68ae9576ea5728948606b39) | 145.20 | 63.56 | Published same-mask comparison |

Repair improved both measures on seven of eight cases. On the eighth, `s3_00994_00494_01994_512`, both fell. Mean merge events rose from 666.75 to 687.00 and mean splits from 2,771.75 to 2,823.38. Voxel precision fell from 0.2476 to 0.2437. The gains do not support a general claim of safer connections.

### Scroll 5 held out, two 256³ cubes

| Method | Raw ERL | Penalized ERL |
|---|---:|---:|
| Connected components | 47.330 | 4.245 |
| Repair | 45.715 | 6.625 |
| Ridge v2.1 | 28.070 | 13.235 |
| Loomline | 34.340 | 11.090 |

Neither method beat the original components on both measures on either cube. Repair added foreground and increased merge events. On the 11 cubes seen by the mask model, Repair improved both scores on all 11. The [tables](RESULTS.md) separate primary, cross-scroll and held-out results by size.

### How much of the added foreground lies near an annotation?

On eight held-out Scroll 3 cubes, about **10.4%** of the 2,105,891 voxels added by Repair lie within two voxels of the resampled annotated centerlines. For the original 73,018,036 foreground voxels, about **24.48%** do. A low fraction could reflect tube width, sparse annotations or misplaced connections. It cannot identify a sheet jump. Ridge v2.1 adds no foreground.

Run `python added_support.py` from the repository root. [ScrollGT v3](https://github.com/jonmarrs/scrollgt/blob/cd496a298e277aeabfc3ede83304f8df869ecc76/src/scrollgt/fibers/eval_trace.py) reports a positive voxel count and rounds precision to four decimals. For each cube, bound the integer count within tolerance for each mask, subtract the original count bounds from the repaired ones, then pool counts. This works because both repairs retain all original support. The rounding bounds are **10.04–10.75%** for Repair additions, **9.63–11.60%** for Guarded additions and **24.47–24.49%** for the original foreground. The limits reflect score rounding alone. The bounds overlap for the two repair methods. We cannot conclude that Guarded improved the placement of added voxels.

### What explains the gain?

A diagnostic relabels the repaired foreground with fresh connected components. Repair has higher penalized ERL on all 21 cubes against this control, and higher raw ERL on none. On Scroll 3 the control gives 205.93 / 11.95. The raw gain over the original benchmark floor relies on filling gaps. The segmentation and label changes make different contributions. [See the four conditions and parity checks](REPAIR.md).

### Original geometry queue

On the eight Scroll 3 cubes, the geometry queue selects just **80 of 22,659** proposed paths. Within four voxels, 66 of 80 agreed with one annotated fiber at both endpoints and at least 90% of samples, versus 40 of 80 length-matched alternatives. Within two voxels, the counts were 33 versus 12. At two voxels the geometry queue led on each of the eight cubes. Mean selected endpoint span was 77.8 voxels, compared with 375.8 for longest-first selection. On the two held-out Scroll 5 cubes only 8 of 20 selected paths passed at four voxels and 3 of 20 at two.

These exploratory counts describe short review seeds. They cannot establish long-range accuracy, reading gains or reviewer time saved. [Selection and matching rules](review/GEOMETRY.md) · [Edit in WEBKNOSSOS or transfer to VC3D](review/NML.md) · [Inspect aligned local CT](review/CT.md)

### Optional Zarr export

```sh
python to_zarr.py outputs/repair-example outputs/repair.zarr --origin 13497 1497 2497 --voxel-um 7.91
python check_zarr.py outputs/repair-example outputs/repair.zarr
```

The example origin is specific to the named cube above. The group stores `labels` and the method’s flag array in local ZYX coordinates with 64³ zlib-compressed chunks, source origin and spacing attributes. A viewer may require manual placement. The optional validation command needs GDAL’s multidimensional Zarr reader.

## Attribution and scope

Waleed ([@waleed2247](https://github.com/waleed2247)), with AI-assisted development, evaluation and documentation. [MIT license](LICENSE). Thanks to Vesuvius Challenge, Villa and the annotators, the authors of fiber_hz_vt, ScrollGT and Loomline. The MIT license covers software and original documentation. The CT-derived figures and fitted review coefficients are covered separately under [CC BY-NC 4.0 with source credits](CT_DATA.md). Data for Scrolls 1 and 3 were obtained from EduceLab-Scrolls, © EduceLab/The University of Kentucky. Scroll 5 uses G. Angelotti et al., Vesuvius Challenge – CT Scans of Herculaneum Papyri. PHerc. 139 [credits and licensing](continuation/FIGURES.md) cover the additional CT views. No raw volumes, original masks or reference skeleton files are bundled.

This is a local evaluation on a public benchmark. Six annotated cubes informed method selection. Other benchmark results were known before the current implementations. The original two-cube target failed. See [exposure and version history](METHOD.md) before interpreting any result as generalization.
