# Can a CT patch recover at a sheet contact?

**The automatic correction failed its prospective target. Keep the original patch.** On 20 new registered fibre walks it rescued two 2 mm passes and lost two. The average length held to the fibre decreased. The code writes separate candidates for inspection. There is no automatic replacement in the production tool.

| Test | Held to 2 mm, original → proposed | Gained / lost | Mean length capped at 2 mm | Median to crossing or end |
|---|---:|---:|---:|---:|
| [12 development walks](dev.csv) | 2 → 6 | 4 / 0 | 0.840 → 1.486 mm | 0.627 → 2.158 mm |
| [20 fresh registered walks](test.csv) | 6 → 6 | 2 / 2 | 1.160 → 1.079 mm | 1.044 → 0.880 mm |

**[Replay both experiments from public data](PUBLIC.md)** · [Original protocol and development replay](REPLAY.md) · [Frozen method](https://github.com/waleed2247/papyrus-ridge-tracer/commit/edef2e3065f59d910f7ffdf0e2f2dda2166d8f44) · [Registration amendment](https://github.com/waleed2247/papyrus-ridge-tracer/commit/f022c9b5a53365c09927839fc6f0f4db08183c34) · [Input lock](https://github.com/waleed2247/papyrus-ridge-tracer/commit/c063f56f0ad14ced722d8d37a565b1f0554f51bd) · [Prediction lock before scoring](https://github.com/waleed2247/papyrus-ridge-tracer/commit/f9787fbe3ee069d63dba933c0dbecf1ab3d3073d)

## One simulated guide on 20 different walks

**The guide missed its target.** After analysing the first 20 cases we froze a second test. The next 20 used the same ordering and exclusions. Twelve walks came within 6 voxels of a disagreement mark and eight came within 6 to 12 voxels. Compare methods within each sample. The two samples differ in their starting difficulty.

| Second sample | Held to 2 mm | Mean length capped at 2 mm | Median to first crossing | Longer / shorter / tied vs original |
|---|---:|---:|---:|---:|
| Original | 0/20 | 0.9535 mm | 0.974 mm | — |
| Automatic recovery | 1/20 | 1.0868 mm | 1.049 mm | 7 / 3 / 10 |
| Guided local correction | 0/20 | 0.9531 mm | 1.030 mm | 2 / 1 / 17 |

Each guided case consumed one rounded point from the scoring fibre at 1.5 mm, an optimistic stand-in for a human click. Of 20 guides, 16 left the original intact. Four edits moved 7,860 of 219,140 valid vertices across the sample (3.59%). No edit triggered a geometry refusal. Cases 7 and 15 improved, case 18 deteriorated and case 2 tied the original. The automatic arm lost length on 1, 11 and 18. There were no original passes to protect in this sample.

### Why a good fit at the guide can still fail

On 18 of 20 originals, the first distance warning came before 1.5 mm. Two examples from a post-test inspection illustrate distinct problems.

- **Case 2.** Automatic recovery increased retention from 0.281 to 2.116 mm. The guided edit used that candidate, but its strength tapered toward the seed. At 0.281 mm the distances to the original, automatic and guided surfaces were 4.72, 4.06 and 4.53 voxels. The guided patch still crossed the 4.5-voxel threshold. At 1.5 mm it was just 1.85 voxels away.
- **Case 18.** The guided patch came within 2.65 voxels at 1.5 mm, compared with 10.31 for the original. Along the earlier path it first exceeded tolerance at 1.020 mm, down from 1.245 mm. Agreement at one point cannot certify the intervening surface.

These checks use the interpolated walk at the stated arclengths, before rounding the distances. The guide came from the same reference used to score the result. No human timing or independent verification of sheet identity was collected.

[Guided rule](GUIDED.md) · [Freeze](https://github.com/waleed2247/papyrus-ridge-tracer/commit/b3f0c2a933ce5d71ff31282ea22ba665b0960717) · [Input lock](https://github.com/waleed2247/papyrus-ridge-tracer/commit/09ed7c61526fe7b606b52474ed65756faccb8259) · [All three predictions before scoring](https://github.com/waleed2247/papyrus-ridge-tracer/commit/5187c4f40c529dc9b82c68e279f7377166ca515c) · [Outcomes](second.csv) · [Guide decisions](guide_lock.json)

## What changed in the automatic method

Starting from a single CT point, the [original solver](../surface.py) estimates a height over a plane. [Recovery](recover.py) follows 192 rays with five settings for the local slope estimate. A median across those correlated estimates proposes a normal displacement. We reduce its weight near the seed, near the rim and where the estimated height is small relative to distance from the seed. That ratio measures departure from the initial plane. It cannot identify a physical contact. Smoothing limits abrupt changes between adjacent rays. A [geometry check](trial.py) can decline the edit.

The eligibility and main outcome were fixed in the [plan](PLAN.md). A gain requires the patch to stay within 4.5 voxels of the fibre for 2 mm after the original failed. Returning after an excursion does not erase it. A distance warning can occur on the other face of the same sheet. All paired exports preserved the seed and projected grid mask and had no coverage loss before 2 mm. That does not establish sheet identity or useful area.

## Which results changed on the first 20 walks?

On the new walks, the two lost passes cost more length than the gains recovered. Four walks changed 2 mm status.

| Fresh ID | Original mm | Recovery mm | Outcome |
|---|---:|---:|---|
| 01 | 1.067 | 2.032 | gained |
| 07 | ≥2.238 | 0.674 | lost |
| 16 | 2.050 | 0.777 | lost |
| 17 | 1.601 | ≥2.247 | gained |

Capped lengths increased on four, decreased on three and tied on thirteen. Without the cap it was five, three and twelve. Four original walks and five proposals ended in tolerance. Their distances are lower bounds because the scoring traces stop at about 2.24 mm. These IDs belong to the fresh sample only.

The same code improved development starts 4, 6, 10 and 11 enough to pass. Starts 8 and 9 kept their original passes. [AndreasHad](https://github.com/AndreasHad04/) deliberately chose places where his [VOLUTA PHerc. 139 v1.1](https://github.com/AndreasHad04/pherc139-unrolled) lost the fibre. His [original readings](../README.md) informed development. In particular, the split at 11 was ambiguous. Neither he nor another independent reader has verified the proposed changes here.

## Costs and risks on the first 20 walks

On fresh cases, fitting the original took 8.69 seconds on average and recovery added 2.29 seconds on CPU, excluding download, validation, export and review. No proposal triggered the geometry cutoff. The edit moved 61.7% of valid grid vertices across the fresh sample and 76.7% in development. Motion reached 38 voxels. The median of the per-patch 99th percentile bend angles increased from 5.31° to 10.00° on the fresh patches. All proposals passed the geometry checks, including the two lost passes. Use caution with these broad edits.

## Selection of the first 20 walks

The solver and scoring rule were locked before opening the new annotation store. The planned native-frame set was empty. The [registered comparison](REGISTRATION.md) uses a separately declared input conversion, fixed before selecting new cases. We retained all 20 drawn from 380 eligible lines. Each came within 6 voxels of a published disagreement mark (median 3.72). Selected seeds were at least 754 voxels apart and at least 700 voxels from development starts. Fitters saw CT and the seed only. The [draw](draw.json) and [outputs](predictions.json) are committed by digest.

The sampling rule finds unrolling disagreements near a registered annotation. Physical contact at those locations remains unconfirmed. The public traces are marked pending. VOLUTA used fibre data in its own development, so the catalogue and the annotations may be related. This trial tests a new set of walks on one scroll. It cannot establish productivity, preservation of the writing face or performance on other scrolls.

Thanks to the [Vesuvius Challenge team](https://scrollprize.org/data) for the CT, hand traces and registration, AndreasHad for the test design, initial contact set and distance scorer, and [Abd Elilah Tauil](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair) and [AndreasHad](https://andreashad04.github.io/pherc139/) for the unrollings behind the mark catalogue. Derived measurements under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
