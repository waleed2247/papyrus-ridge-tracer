# What transferred from PHerc. 139 to PHerc. 332?

**The 19/19 result did not repeat.** On ten new ATLAS patches, the four frozen checks sent six of eight failed extensions to review, up from three using the original OneSheet checks. Each screen also referred one of the two successes. The extra alerts helped here, but two of the three patches the new rule cleared still failed. A pass cannot certify that an extension stays on one sheet.

[Reproduce the experiment](REPLAY332.md) · [All counts and denominators](tallies.csv) · [Original PHerc. 139 study](../TRACKS.md)

## First test, frozen before scoring

We [froze the rule](https://github.com/waleed2247/papyrus-ridge-tracer/tree/96358a0e465269dc062d6ce9e09a5839dc786049/continuation/fibers/coverage/rescue/external), [identified the samples](https://github.com/waleed2247/papyrus-ridge-tracer/tree/8c2695ce7b546b6d8b704e4a909059c3c49a5948/continuation/fibers/coverage/rescue/external) and [published the decisions](https://github.com/waleed2247/papyrus-ridge-tracer/tree/0439bd9c858a35efdeedd3f9b5af8fceb124c0c3/continuation/fibers/coverage/rescue/external) before comparing predictions with the withheld extensions. The original two checks ask whether the cutter refused or retained too little of the whole patch, and whether the winding votes were insufficient or disagreed. The four checks add low track coverage on the whole patch and low cutter retention on new growth. A referral asks for inspection. No CT predictions were changed or corrected by these checks.

Each table cell below gives **failures referred / failures, then successes referred / successes**. A success referred is a false alarm relative to the benchmark. The growth-only column asks solely whether fewer than half of new vertices found a track. It was specified as a separate diagnostic [before the vertex returns](../TRACKS.md#map-track-support).

| Sample | Original two | Frozen four | Growth coverage alone |
| --- | --- | --- | --- |
| PHerc. 139, 39 settings on 13 sites, development | 12/19, 8/20 | 19/19, 8/20 | 17/19, 3/20 |
| PHerc. 332, [ATLAS 4500](scores45.csv) | 1/4, 0/1 | 3/4, 0/1 | 3/4, 0/1 |
| PHerc. 332, [ATLAS 5500](scores55.csv) | 2/4, 1/1 | 3/4, 1/1 | 1/4, 1/1 |
| **ATLAS total** | **3/8, 1/2** | **6/8, 1/2** | **4/8, 1/2** |
| [First graph diagnostic](scores_graph.csv), 24 windows on 16 meshes | 11/12, 7/12 | 11/12, 7/12 | 9/12, 2/12 |
| [Second graph test](scores_next.csv), 32 new sources | 21/22, 4/10 | 21/22, 4/10 | 16/22, 1/10 |
| [Final lower band](scores_lower.csv), 32 more sources | 13/24, 1/8 | 14/24, 1/8 | 17/24, 0/8 |

### What the starting strip concealed

- **atlas_4500_003** passed at 115/121 votes for one winding, barely above 95%. The start contributed 61/61 and the extension only 54/60. The cutter retained all 56 growth quads. On the reference, 140 positions were uncovered and 257 were too far away, for 24.81% combined.
- **atlas_5500_004** passed with 113 unanimous votes. Only 42 of 100 new vertices voted, compared with 71 of 100 at the start. All 56 growth quads survived. The benchmark found 78 uncovered and 254 distant positions, or 20.75% combined.
- Of the three new ATLAS referrals from the four checks, two came from low whole-patch coverage. The third, **atlas_5500_000**, came from growth retention. It narrowly failed at 10.75%, and the cutter also objected to its unchanged reference. Counting this as a detected physical jump would be misleading.

The separate regional checks considered coverage below half, fewer than 30 votes, less than 95% agreement on a regional winding and different leaders across two well-supported halves. Adding their union to the four checks **after examining these data** would give 8/8 and 1/2 on ATLAS and 12/12 and 7/12 on the first graph set. The next set tests that combination prospectively.

## Second test, two additional reviews

We [specified the comparison](https://github.com/waleed2247/papyrus-ridge-tracer/tree/f8e5547697e4b9221eac6ae8763e2a3d2903b8f8/continuation/fibers/coverage/rescue/external) and [locked 32 decisions](https://github.com/waleed2247/papyrus-ridge-tracer/tree/b6e2550e8c688ff23b4c9e4041c4cd0dc4e15277/continuation/fibers/coverage/rescue/external). We required at least one more failure referred without any extra successes referred. **That target failed.** The extended rule went from 21/22 to 22/22 failures and from 4/10 to 5/10 successes. It required 27 reviews for 32 patches. Low growth support alone caused both changes. Each passed the full cutter with 119/119 quads and the growth cutter with 56/56.

![The two additional PHerc. 332 referrals, split into the 100 starting vertices and the 100 extension vertices](support.svg)

Patch 019 had 210 uncovered and 488 distant positions (43.63% combined). Patch 030 had 36 uncovered and 33 distant (4.31%). All 48 votes on its extension agreed. The gap in support warrants caution, but on its own does not show why coverage is missing.

## How stable is a coverage warning?

1. **Move the solving window.** Repeating the same ten predictions in [5000,6000) changed one decision. The [lower](moved45.csv) and [upper](moved55.csv) ATLAS tables show that atlas_4500_000 went from 96 to 113 votes on 200 vertices. All vertices were inside the track heights both times. The four-check result dropped to 5/8 and 1/2. Among points numbered on shared tracks, 99.92% were numbered again, yet only 24.15% of the original sampled source indices recurred. These are [point identities](overlap_audit_full.json), independent of agreement about winding numbers.
2. **Keep the solve fixed.** OneSheet takes every third numbered point across the window. We also ran the other two offsets and a dense diagnostic. The original offset reproduced every primary decision. On the second graph set, changing only the offset flipped the low-growth warning on 7/32 patches. For 019 the counts were 34, 32 and 31. For 030 they were 48, 49 and 51. The latter crosses the cutoff without changing any CT geometry. These [offset tests](phases.csv) came after scoring.

## Final test, lower band

We [specified a stability check](https://github.com/waleed2247/papyrus-ridge-tracer/tree/26fd2c12bb6e6a112f87250a3cef962a54f3ef15/continuation/fibers/coverage/rescue/external) and [locked all decisions](https://github.com/waleed2247/papyrus-ridge-tracer/tree/191dbb2a1b0ae1e661a3583dde63feabf4538578/continuation/fibers/coverage/rescue/external) on another 32 previously unused source meshes in [4500,5500). We kept the four original warnings and added a referral when **all three offsets** had fewer than 50 votes on the 100 new vertices. A mixed result is recorded separately. The target was at least one additional failure referred with zero additional successes.

| Lower-band screen | Failures referred | Successes referred | Misses | Total reviews |
| --- | ---: | ---: | ---: | ---: |
| Original two checks | 13/24 | 1/8 | 11 | 14 |
| Frozen four checks | 14/24 | 1/8 | 10 | 15 |
| Low growth coverage alone at the original offset | 17/24 | 0/8 | 7 | 17 |
| Low growth coverage alone at all three offsets | 15/24 | 0/8 | 9 | 15 |
| **Four checks plus low coverage at all three offsets** | **21/24** | **1/8** | **3** | **22** |
| Previous extended screen from test two | 22/24 | 1/8 | 2 | 23 |

**The stability check met its target against the frozen four.** All seven added cases failed. The previous extended rule caught one more with the same number of false alarms. This comparison does not establish an advantage for three offsets. The only false alarm from the four checks was a cutter refusal with 159/1,600 positions outside tolerance. A failure requires more than 160.

All three [unstable cases](stable_lower.csv) failed on this set. One, **next_4500_024**, escaped the stability check despite 60.25% of the growth being outside tolerance. Its three counts were 49, 54 and 49. On **next_4500_009**, all 133 votes agreed, including all 57 new votes. The cutter kept every eligible quad, yet 299/1,600 positions fell outside tolerance (18.69%). On next_4500_018, 57/60 new votes agreed, exactly the inclusive 95% cutoff, with 18.25% outside tolerance. The practical output is a support map and a review queue. An unstable count deserves inspection. A high count can still occur on a poor fit.

## How to interpret this experiment

- **Unit of evaluation.** We generated 98 new CT extensions on one other scroll, scoring 1,600 growth positions per fit. The first ten [ATLAS-30K](SAMPLING.md) cases were the primary transfer test. Two pairs share source groups. The following sets of 24, 32 and 32 cases use graph references related to the tracks. The first graph set even shares some geometry with ATLAS. Each later set excludes prior source IDs and windows within two pitches of earlier reference vertices. The groups are reported separately. None is a second independent scroll.
- **Outcome.** This is reference agreement, using the existing CPU [benchmark scorer](../../../../BENCHMARK.md), normals and a three-voxel lateral tolerance. A position is counted once if uncovered or, when covered, at least half the default sheet spacing away along the normal. We used the upstream fallback of 13 × 9.4 / 9.596 voxels per sheet because explicit neighbors were unavailable. Failure means strictly more than 10% in the 40 × 40 extension. The test measures neither physical sheet identity nor prevention of jumps during growth.
- **Controls.** The untouched ATLAS [lower](reference45.csv) and [upper](reference55.csv) references have zero error by construction. Two of ten still triggered the four checks. Growth sparsity alone triggered zero. The failure denominator here is zero. Controls and moved windows never add new trials.
- **Missing inputs.** All sampled grids are complete. A cutter refusal is an alert and leaves the growth retention fraction unknown. The first graph set had 7 refusals, the next had 19, and the final set had 6. Thus 15 of the 22 failures referred by the extended rule in the second set already triggered a refusal. With all four inputs measured, that comparison was 6/7 to 7/7 failures and 0/6 to 1/6 successes. In the last set the stability comparison on complete inputs was 9/19 to 16/19 and 0/7 to 0/7. Every decision was resolved. See [complete and partial counts](tallies.csv).
- **Replay.** We kept all cases. Two starting strips needed an extra 32 level-3 voxels of CT padding, graph_5500_022 and next_4500_011. We checked all prediction hashes, repeated CPU scoring, and compared the whole-patch votes to OneSheet's original script. A separate NumPy/SciPy point-to-triangle implementation matched the uncovered and distant counts for all 98 cases. The support map codes are A for majority, D for dissent, a dot for no nearby track and X for outside the solved height range. Each string has ten rows of twenty vertices, starting strip on the left. Dense diagnostics can have tied nearest points. Only the original one-in-three offset controls the frozen four. This work is a local replication. Independent verification of the new PHerc. 332 outcomes remains open.

## Independent return on PHerc. 139

Pray Apostel [returned 52 patches](https://github.com/praysimanjuntak/onesheet/tree/2d9185adbdd8f0733e2e926b2edc918fce7aedef/results/extension-changed) using the supplied grids. Our [checker](check_return.py) matched all 18,960 positions to those grids and regenerated all 156 region summaries from the returned votes. On w058 L0, the successful control has 29/100 growth votes and the three failures have 36, 39 and 40. All agree with the starting winding. A vote measures local support. It cannot establish which sheet the rest of the surface follows.

The low-growth flag alone gives 17/19 failures and 3/20 successes on the changed fits, and 5/5 and 3/8 on the original controls. Adding all regional alerts to the four checks raises false alarms from 8 to 11 on the changed fits and from 4 to 5 on controls. These results involve known cases. For a fresh independent test, record the start, direction, growth width, scan, grid and track window first. Preserve every proposal and record its votes before opening any reference or human reading.

Credit to Pray Apostel for OneSheet and the PHerc. 139 measurements, Matt Watts for lattice-unroll, Samir Lerognon for ATLAS, Mihajlo Nestorović for the benchmark, and the Vesuvius Challenge teams for scan data, fields, tracks and references. See [source pins](REPLAY332.md), the [ATLAS license](atlas_license.txt) and [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for derived challenge measurements. No raw scan data or surfaces are redistributed here.
