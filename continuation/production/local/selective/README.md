# Selective corrections for registered GrowPatch extensions

Can an operator get a useful fraction of the geometric improvement while inspecting fewer changes? We tested a limit of 16 edited blocks per 64-block surface. [Frozen rule and decision criteria](https://github.com/waleed2247/papyrus-ridge-tracer/commit/8de3eec7bbf487dbac8d7f2a5a0b615ec3aeb619) · [Replay](REPLAY.md) · [Timed operator pilot](CLOCK.md)

## Eight continuous surfaces

Each extension on PHerc. 139 spans approximately 15.2 mm in each direction. These are the same eight previously studied, spatially related tasks. The new selection rule was frozen before its first evaluation. The aggregate area counts work per task, so overlapping papyrus can contribute more than once.

| Input or correction | Reference errors / 819,200 | Connected area (mm²) | Changed blocks / 512 | Fixed / damaged sites |
|---|---:|---:|---:|---:|
| Registered GrowPatch | 91,317 | 1,600.351 | 0 | — |
| Full smoothing | 84,780 | 1,617.387 | 510 | 7,963 / 1,426 |
| Selective smoothing | 88,744 | 1,607.100 | 128 | 3,373 / 800 |

**The full-surface test passed.** All eight selective comparisons had fewer errors and greater connected reference area. Three surfaces still failed the 10% error threshold. The selective rule retained 39.6% of the area gain from full smoothing with 25.1% of its changed blocks. That works out to 0.0527 versus 0.0334 mm² gained per changed block. An edited block need not take a fixed amount of work.

The aggregate hides local harm. Of the 128 selected blocks, 62 contained fewer reference errors, 49 tied and 17 got worse. The worst had 72 additional errors. These counts group reference sites by their grid index. Changing a triangle can affect a reference site in an adjacent block. [All eight cases](results/full.csv) · [Block maps and calibration details](results/details.json)

## Matched comparison with Udeme Ekanem's tiled blend

**The matched test missed its goal.** Selective correction tied GrowPatch on every strip. It finished ahead of the tiled blend in aggregate because of a single loss for the blend on C. The blend had fewer errors on A and D. Full smoothing had the largest connected area here.

| Method on identical strips | Errors / 15,360 | Connected mm² | Changed blocks after interpolation |
|---|---:|---:|---:|
| GrowPatch (resampled) | 3,000 | 20.1475 | 0 |
| Full smoothing | 2,991 | 20.1684 | 16 |
| Selective smoothing | 3,000 | 20.1475 | 6 |
| Ekanem tiled blend | 3,079 | 19.9241 | 24 |

The matched inputs are the middle 16 rows of A, C and D across the full extension length, each about 0.71 × 15.2 mm. These narrow ribbons are correlated with the full cases. Each arm ran from the same registered GrowPatch grid and checked edge on each strip. We ran [the original tiled solver](https://github.com/udemex10/vesuvius-surface-patches/tree/d3c61e784fad8b75001ce43e18de0d3cb8fb5856/growpatch-blend/scripts) with the shared 32-voxel settings, retaining the dense output and restoring checked columns before evaluation. It solved 497 of 540 tiles. All other grids were also sampled at 3× resolution along each axis for the comparison. The unresampled GrowPatch control had the same aggregate area and error count. None of this tests the blend on an entire 15 mm square, or reproduces its own hand-labelled benchmark.

On A the selector and full smoother abstained because calibration lacked support. All methods had zero connected area there. On C and D the selector chose two blocks apiece. Interpolation spread each edit into a third block. No target changed pass/fail status under selective correction. All methods failed two of three strips. Against raw GrowPatch, the blend eliminated 5 net errors on A and 1 on D, but added 85 on C. The apparent selective advantage over the blend offers no evidence of a gain over GrowPatch. [Per-strip scores](results/strip.csv) · [Direct label changes](results/versus_blend.csv)

## How much time could the gain cover?

The numerator is an area proxy. A target needs coverage within three voxels tangentially and absolute normal error below half the nominal inter-sheet distance. All four corners of a reference quad must pass, with a path of passing quads to the first growth column. This does not prove sheet identity or ink visibility.

For the eight tasks the selective method gained **6.749 mm² (0.42%)** over GrowPatch. At these areas, equality in area per hour occurs when selective time equals comparator time multiplied by the area ratio. For every hour spent on raw GrowPatch the selective workflow could spend only **15.2 extra seconds** before losing that advantage. Against full smoothing it needs to **save 22.9 seconds per hour** to break even. The margins assume the observed areas are retained. Human editing could change both areas. No human rate or labour saving has been measured.

CSV seconds are incremental wall time for refinement during this run. GrowPatch is already computed. Zero denotes no additional solver. CPU contention, cache warmth and separate preparation and resampling costs prevent a fair speed comparison. The [blinded pilot](CLOCK.md) charges all review time including rejected suggestions and awards area only after independent CT review.

## Inspect the candidate

This research command takes the registered PHerc. 139 run folder with surface/, known.png, area.png and a populated M7 L0 cache. It requires the 320 × 360 filled rectangle including 40 checked columns on the left. For unregistered ordinary TIFXYZ see the [separate native workflow](../native/README.md). The selective experiment has not changed its default.

```sh
python -m pip install -r ../../requirements.txt
python predict_review.py "$RUN" "$LEVEL" ./inspect
```

Compare inspect/candidate with the original on CT. The result is cropped to the filled rectangle and keeps global XYZ. The original is untouched. In review.csv each row describes one changed block, in descending order of displacement energy. Row and column indices start at zero in that crop. XYZ identifies the original position of the largest shift in the block. Energy measures coherent movement, not the probability of an error. Inspect across block boundaries and retain the original when unsure. An empty queue can mean calibration failed. Inspect audit.json for a null bias or guard refusal.

[All numeric summaries](results/summary.csv) · [Study plan](PLAN.md) · [Code](selective.py)
