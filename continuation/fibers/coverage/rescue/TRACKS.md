# When all the votes agree but most vertices have no vote

**Follow-up.** We [verified the returned vertex maps and tested on another scroll](external/RESULTS.md). The 19/19 figure below comes from the development cases. The new primary test missed two of eight failures.

**Six of the seven PHerc. 139 fits that passed both OneSheet checks despite failing the benchmark had track votes on fewer than half their vertices.** For the seventh, the cutter kept 83% of the patch but only 70% of the new growth. These are two different reasons to inspect an extension.

[Map track support from cached windings](#map-track-support) · [52 fits](track_support.csv) · [All scores](track_scores.csv) · [Cutoff sensitivity](track_sweep.csv) · [Reproduction](#reproduce-the-tables)

![The seven missed fits, their track coverage and winding agreement](track_plot.svg)

## What the independent run established

Pray Apostel ran the [OneSheet winding check](https://github.com/praysimanjuntak/onesheet/blob/dd5ddaa8848dadb0ae916179b445dd50159bccb5/docs/unwrapping.md#how-clean-are-the-patches) on the 52 supplied surfaces. He [recorded his expectations](https://github.com/praysimanjuntak/onesheet/blob/dd5ddaa8848dadb0ae916179b445dd50159bccb5/src/winding/plans/extensions-changed.md) before counting and [returned votes by patch](https://github.com/praysimanjuntak/onesheet/tree/dd5ddaa8848dadb0ae916179b445dd50159bccb5/results/extension-changed), including the number of vertices that found a track. All 13 controls reproduced the earlier agreement fractions and decisions. Our existing [importer](returned.py) accepted all three windows. We also checked the 52 records against his [combined table](https://github.com/praysimanjuntak/onesheet/blob/dd5ddaa8848dadb0ae916179b445dd50159bccb5/results/extension-changed.csv).

The other 39 fits are alternate CT settings at those same 13 cases. A failure means over 10% wrong or uncovered on [Mihajlo Nestorović’s benchmark](../../../BENCHMARK.md). A referral means a request to look, including cases with insufficient evidence. The benchmark measures agreement with a public reference mesh. Physical sheet identity can remain uncertain.

| Screen on 39 changed fits | Failures referred / 19 | Successes referred / 20 |
| --- | ---: | ---: |
| Whole-patch cutter | 9 | 3 |
| Winding check | 8 | 5 |
| Either original check | 12 | 8 |
| Either original check plus low coverage | 18 | 8 |
| Either original check plus low coverage and growth-only cutter warning | **19** | **8** |

The last row keeps all 20 original referrals and adds seven. It sends **27 of 39** fits to review. The extra checks were combined after seeing these results. The independent operator measured the winding votes. The [prospective PHerc. 332 result](external/RESULTS.md) was 6/8 failures and 1/2 successes on ten primary ATLAS fits.

- **Coverage** is `seen / vertices`. The denominator includes every valid stride-four vertex on the whole patch, even outside the numbered tracks’ height range. We mark low coverage when `2 × seen < vertices`. Zero support requests review even if the fit is good. Agreement only counts vertices that voted. OneSheet requires at least 30 votes and at least 95% agreement.
- **Growth** uses the existing full cutter run. The extra warning counts only eligible quads with all four corners in new growth and checks whether fewer than 80% survived. On w059 L1, narrow principal, all 238 start quads and all 17 boundary quads survived. Of the growth quads, only 213/306 survived. This fit had 476/720 track votes and 97.27% agreement.
- **Dependence** matters. Seven missed fits represent five distinct extensions. On 33 distinct alternate geometries the combined warning kept all 16 failures. It also referred 5 of 17 successes keeping the narrower starts or 8 of 17 keeping the wider ones. The [geometry key](../README.md) includes the last eight starting columns, the dense growth and the validity mask.
- **Cutoff sensitivity** matters too. At strictly below 45% the combined screen kept 17/19 failures. Below 47.5% it kept 18/19. Below 55% it kept 19/19 but also 10/20 successes. Two original w058 L0 controls sharing one extension passed the benchmark at 9.75% wrong with just 58/200 and 91/260 votes.

## Does the starting strip matter?

Yes for coverage. We compared the actual XYZ samples. Widening the starting strip from 40 to 64 columns adds 60 sampled vertices while leaving all common XYZ values byte-identical. Across all four settings, it adds 33 hits at w058 L0 and 17 at w056 L0. None of those eight comparisons flips the winding decision. Full-patch totals alone cannot tell us where the other hits occurred.

At w058 L0 with the same 40-column start, the control had 58/200 votes and 9.75% wrong. The three alternatives had 65, 68 and 69 votes and 15.50%, 17.06% and 20.31% wrong respectively. **Every vote agreed on every fit.** Because the start is identical, all three worse fits gained hits in the new growth. A higher hit count alone would rank these fits backwards. For example, 69/200 hits could include anywhere from 11 to 69 growth hits using the paired totals alone. The shared start accounts for at most the control’s 58 hits. That range crosses both 30 votes and 50% growth coverage.

## Can fibers shorten the queue?

The earlier [one-third fiber override](README.md) would send only 10/19 failures and 3/20 successes to review on these 39. We therefore keep all alerts. A separate ordering experiment puts sparse fits first, retains both-screen alerts and moves eligible single-screen alerts with strong seed-reaching fiber support later. It uses the growth cutter and the full winding check. The first group contains all 19 failures and three successes. Deferring eligible short fits instead gives 19 and two. Even the simple rule “80 columns or sparse” gives 19 and three. These data do not establish a benefit specific to fibers.

A known failure remains. On the [63 simulated between-sample changes](between_samples.csv) of nine short controls, the combined screen referred 11/12 failures and 24/51 successes. The w059 L1 40-column growth with a positive one-voxel bow reached 11.38% wrong while all sampled vertices stayed fixed. It had 167/260 votes. Neither changing the coverage readout nor inspecting the same sampled points more closely can detect that change. These correlated stress cases are reported separately.

## Map track support

With the numbered windows already on disk, [download this one script](track_overlay.py) and run it in the OneSheet environment. It reads the OneSheet checkout containing the returned tables and the original handoff directory. Each window needs its original `patches/`, `windings/` and `axis.json`. Use an empty destination name that does not exist yet. From the OneSheet checkout run

```sh
python track_overlay.py . /path/to/handoff /path/to/new-output
```

The script runs locally without solving tracks again. It checks the grids, upstream voting code, returned tables and all 52 vote totals, winding numbers, agreement fractions and decisions before writing. If all windows originally shared one axis file, supply `--axis /path/to/axis.json`.

- `index.html` maps patch-majority votes, other votes, locations without a nearby track and locations outside the available track heights. The line divides the approved start from growth. Each tile is one sampled vertex.
- `track_votes.csv` contains the patch ID, zero-based row and column in the stride-four grid, state, branch-adjusted vote and patch majority. This is the only file needed to share the spatial results.
- `regions.csv` compares start, growth and full-patch coverage. It recomputes each region’s leading vote using the existing full-patch angular convention. Compare each region’s leader with the patch leader. A unanimously different winding can have perfect internal agreement.

**Status.** The public tables contain totals. They cannot locate individual missing votes. The renderer and vote reconstruction were tested with synthetic numbered tracks on the 52 real grids (18,960 valid vertices), including rejection of mismatched results. Actual per-vertex maps await a cache replay. No vote positions have been inferred from totals.

**Regional checks, specified before seeing the vertex maps.** Keep the four review triggers above. Separately report growth-only support below half, fewer than 30 growth votes, less than 95% agreement among growth votes, and a change of leading winding between start and growth when both meet the 30-vote and 95% tests. Use the patch angle convention throughout. Count both new failure referrals and new false alarms, keeping controls separate. The [returned vertices and transfer tests](external/RESULTS.md) are now available.

## Reproduce the tables

Use the [benchmark environment](../../../BENCHMARK.md) and Python 3.12. Run from this directory. The table audit requires no CT or track cache.

```sh
WORK=$(mktemp -d)
OS="$WORK/onesheet"
git clone --filter=blob:none --no-checkout https://github.com/praysimanjuntak/onesheet.git "$OS"
git -C "$OS" checkout dd5ddaa8848dadb0ae916179b445dd50159bccb5 -- results/extension-check.json results/extension-changed results/extension-changed.csv src/winding/link_windings.py
python returned.py "$OS/results/extension-changed" "$OS/results/extension-check.json" "$WORK/returned.csv"
python track_study.py "$OS/results" "$WORK/audit"
for x in support scores sweep; do cmp "track_$x.csv" "$WORK/audit/track_$x.csv"; done
python track_plot.py > "$WORK/plot.svg"
cmp track_plot.svg "$WORK/plot.svg"
```

For the paired XYZ check, extract the [original handoff](REPLAY.md#obtain-new-winding-measurements) to `$GRIDS`. The tests use temporary synthetic tracks and require no external cache.

```sh
python track_study.py "$OS/results" "$WORK/paired" --grids "$GRIDS"
python test_tracks.py "$OS/src/winding/link_windings.py" "$GRIDS" "$OS/results/extension-changed"
```

Credits go to Pray Apostel for OneSheet and the independent count, Matt Watts for lattice-unroll, Mihajlo Nestorović for the benchmark, G. Angelotti et al. and the Vesuvius Challenge for CT and reference surfaces, and the [fiber and registration contributors](../../FIBER_FIELD.md). Derived measurements are subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
