# Does it help to put a guide where two tracers part?

**Yes for one simulated decision, with an important limit.** On 43 previously scored PHerc. 332 windows we kept the same 21 requests and changed the point within each patch. The guarded CT selector gained 2.29 mm² of connected reference area and two more patches passed. Simply using GrowPatch without a guide still did better than either guided CT strategy.

[Try the split locator on two registered meshes](LOCATE.md) · [See the additional test starting from refined GrowPatch](#does-it-add-anything-to-refined-growpatch) · [See the five PHerc. 139 comparisons](EARLY139.md)

[Locked plan](https://github.com/waleed2247/papyrus-ridge-tracer/blob/26e80a6f3dd364a3e1d9f81ab489178ef6d25db8/continuation/production/transfer/divergence/PLAN.md) · [Point choices](points.csv) · [Per-window outcomes](decisions.csv) · [All comparisons](comparison.csv)

| Method | Simulated requests | Connected mm² | Bad sites | Failed / 43 |
|---|---:|---:|---:|---:|
| Wide CT | 0 | 108.38 | 5,895 | 11 |
| Fixed point, guarded | 21 | 107.87 | 6,207 | 10 |
| **Split point, guarded** | **21** | **110.16** | **5,191** | **8** |
| Fixed point, guarded | 43 | 107.85 | 6,230 | 10 |
| Split point, guarded | 43 | 109.43 | 5,536 | 9 |
| VC3D GrowPatch | 0 | 118.30 | 1,728 | 3 |
| GrowPatch + smooth | 0 | 118.45 | 1,662 | 2 |

## What changed?

[AndreasHad](https://github.com/AndreasHad04/) suggested starting two tracers from the same place and putting the guide where they separate. We applied this to the [earlier guide study](../../../joint/effort/README.md). The original wide CT grid and registered GrowPatch fit share a checked starting strip. We look for the first growth column where an 11 × 11 neighborhood has a median gap of at least half the nominal sheet spacing along the wide grid normal. This happened in **18 of 43** windows, including **10 of 21** requested first. The rest use the largest median gap. This fallback can suggest a point even when both tracers agree closely. Parameterization and local geometry can affect the gap.

The [request order](../../../joint/effort/queue43.csv) remains fixed. For each request we simulate the exact reference coordinate at either the selected row and column or the original fixed point (20, 69). We switch from wide CT to an existing joint or pilot fit only if its closest triangle beats wide by more than three L2 voxels. GrowPatch helps place a guide and is scored separately. It never becomes a CT selector option. We do not refit either mesh through a mark.

We exclude both 11 × 11 neighborhoods on every arm. This leaves 59,168 sites and 122.15 mm² of eligible reference area. Counts differ from both earlier studies because the exclusions changed. A bad site is uncovered or at least half the nominal spacing away along the reference normal. Over 10% bad sites fails a window. Area counts passing reference quads linked by shared edges to the first growth column. The two excluded neighborhoods can interrupt connectivity.

## Where did it fail?

- Moving 21 guarded requests from fixed to split improved eight windows, reduced area on one and tied on 34. The two rescues, fresh_030 (444 to 116 bad sites) and fresh_036 (406 to 79), account for 69% of the area gain. Both crossed the gap threshold. The loss on fresh_003 (17 to 23) came from the fallback.
- Offsetting the marks by −3 or +3 voxels along the reference normal shrank the gains over fixed placement to 0.895 or 0.249 mm². Both comparisons had the same number of failures as fixed placement.
- With the nearest-fit selector and no margin, the split point **lost 0.734 mm²** and raised failures from nine to ten at 21 exact marks. More requests also gave no guarantee of improvement.

This retrospective test isolates placement. Both tracers can go wrong together. The graph references can switch sheets. Their windows share a source region. Exact simulated coordinates say little about what a person can see or how long a correction takes. Human time and recovery on new contact sites remain untested.

## Does it add anything to refined GrowPatch?

We [fixed a follow-up](https://github.com/waleed2247/papyrus-ridge-tracer/blob/8c91dda61eb7562f900e7f79cf084da36494161f/continuation/production/transfer/divergence/CONTROL.md) after seeing the first comparison. We began with the smooth surface and only requested guides on the 18 cases with a clear split. We changed to wide CT if it beat the smooth surface by more than three voxels at the mark. Both guide locations use the same 18 cases and all 43 still count. The marks select a whole existing surface. They cannot resolve a local defect if neither fit captures it.

| Starting from smooth | Requests | Switches | Connected mm² | Bad sites | Failed / 43 |
|---|---:|---:|---:|---:|---:|
| Keep all surfaces | 0 | 0 | 118.452 | 1,662 | 2 |
| Exact fixed | 18 | 0 | 118.452 | 1,662 | 2 |
| Exact split | 18 | 2 | 118.547 | 1,565 | 2 |
| Split −3 voxels | 18 | 2 | 118.547 | 1,565 | 2 |
| Split +3 voxels | 18 | 1 | 118.511 | 1,600 | 2 |

With exact split marks only fresh_001 and fresh_014 switched. Their combined gain of 0.09475 mm² equals the most an all-knowing choice between these two surfaces could gain on those 18 cases. Even that leaves both failures. The two signed offsets are idealized sensitivity checks. No evidence here establishes that asking someone to place 18 marks is worth the time. A more promising use is to identify where both fits need a local repair.

[All guard distances and switches](switches.csv) · [All six tests and the area ceiling](strong.csv)

## Replay

From this directory, use the [parent environment and transfer workspace](../README.md). The seven offline tests check synthetic placements, common masks and the published comparison arithmetic. The full run uses the same W and UP shell variables as the parent replay and requires the paired GrowPatch and smooth meshes. It checks 162 additional public CT chunks (324 MiB). Add --offline to the fit command to require a populated CT cache.

```sh
python -m unittest test_diverge332 test_strong332
python fit43.py "$W" "$W/fits43" --jobs 2
python diverge332.py "$W" "$UP" "$W/fits43" "$W/pairs" "$W/divergence"
for f in points.csv decisions.csv comparison.csv; do
  cmp "$f" "$W/divergence/$f" || exit 1
done
python strong332.py "$W" "$UP" "$W/fits43" "$W/pairs" "$W/strong"
cmp switches.csv "$W/strong/switches.csv"
cmp strong.csv "$W/strong/strong.csv"
```

The replay checks all 129 CT prediction hashes, 86 paired GrowPatch hashes, original CT masked scores and original guide distances. It writes point choices before loading the references for scoring. In decisions.csv, center denotes the exact reference mark at the named placement. In comparison.csv, gains, window wins and losses, rescues and new failures are relative to the named comparator.

[Data and credits](../../../joint/REPLAY.md#attribution) · [MIT code](../../../../LICENSE). Developed with OpenAI Codex.
