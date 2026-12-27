# Where should an unwrapper look first?

**Inspect a choice between two unrollings on real PHerc. 139 CT.** Open an offline review file to follow a sheet from P through five parallel sections, toggle the CT trace, and export A, B or uncertain. A choice exports full-resolution XYZ for checking in VC3D. A supported choice can generate a separate narrow TIFXYZ strip. Neither source mesh is edited. The post-test strip exporter also generated the known miss at 048, so inspect every route.

[Rebuild the review file](REPLAY.md) · [Export a reviewed TIFXYZ strip](STRIPS.md) · [Use a new places CSV](REPLAY.md#use-your-own-places) · [Run the timed trial](TRIAL.md) · [Frozen plan](PLAN.md) · [Scorecard](results.json)

**[Why we missed 081 and what happened on two scrolls](TRANSFER_RESULTS.md).** The short view matched 13 of 15 calls on 78 additional rows. It left 63 unanswered. A longer view added five matches and four errors, including three errors on PHerc. 1451. The short view remains the default.

## Result at 100 places

A 20-place review list included **5 of 8** OneSheet errors against a hand-fibre endpoint key. The strongest simple rule included 4. Separately, the CT tracer offered 9 suggestions among 38 OneSheet abstentions. **8 matched the key and 1 missed.** Keep a human in the loop. These are checks of a queue and suggestions. No reviewer has yet demonstrated a time saving.

| Review order among 62 answered places | Errors in first 10 | First 20, primary | First 30 |
|---|---:|---:|---:|
| CT evidence plus OneSheet diagnostics | 3 | **5** | 5 |
| Smallest gap between mark distances | 3 | 4 | 5 |
| Largest distance to nearer mark | 3 | 3 | 3 |
| Least agreement among six runs | 0 | 3 | 4 |
| Uniform expected | 1.29 | 2.58 | 3.87 |

The [frozen rule](https://github.com/waleed2247/papyrus-ridge-tracer/commit/26a25017d13d51e88a9804e9aa198dfe93b44492) passed both targets, narrowly. The 20 reviews also included **15 correct calls** and missed **3 errors**. Ten and thirty reviews are post-test sensitivity checks. The lead over the gap rule disappears at those budgets. In a uniform sample of 20 from the 62, the exact chance of at least 5 hits given 8 errors is 6.35%. This descriptive comparison does not establish superiority over the competing rules. Do not interpret the first two hits as a new stopping policy.

| Handoff to an operator | Match | Miss | Unresolved |
|---|---:|---:|---:|
| Published OneSheet calls | 54 | 8 | 38 |
| Strong Papyrus Ridge preferences alone | 35 | 2 | 63 |
| Keep OneSheet calls and offer strong preferences on refusals | 62 | 9 | 29 |

These are alternative counts on the **same 100**. The last row assumes taking every proposed extra choice. Automatic acceptance could introduce errors. At 048 the supplement was wrong. At 081 both methods favoured the wrong endpoint and our queue put it 59th. See 065 for an example where prioritising a disagreement was useful. The short file contains ranks 1–20 and all nine proposed additions. The full file also covers the misses outside the queue.

## Why this is a separate experiment

[Pray Apostel](https://github.com/praysimanjuntak) tested [OneSheet](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/docs/unwrapping.md#forty-walks-that-anonymouscat-drew) against our [40 walks](../recovery/PUBLIC.md) and reported 28 exact original meshes with all 40 lengths within a voxel. His solver led on capped mean retention (1.343 vs 1.057 mm) and passes (10 vs 6). His [plan](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/src/winding/plans/follow-forty.md) notes a second-set walk 18 digest discrepancy despite the start table matching. Its cause is unresolved. First-set walk 18 was near a OneSheet development site. These are different observations.

Our [recount](forty.py) of his [published rows](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/results/follow-forty.json) finds 4 passes in common, 6 for OneSheet only, 2 for Ridge only and 28 for neither. Even perfect whole-patch selection would give 12/40. Beyond 0.5 mm the disagreement mask covered 2,596/7,462 samples (34.8%) and contained 1,267/2,348 misses (54.0%). The original scorer used the hidden fibre to locate samples. This is a retrospective pointwise observation. Agreement still missed many errors. On first-set walk 9 all 187 sampled positions met the agreement rule, but OneSheet crossed tolerance at 0.534 mm. On walk 10 all 161 samples in disagreement were in tolerance for OneSheet. Neither statistic routes a new case by itself.

The new **100 places** come from [OneSheet's separate draw](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/src/winding/plans/follow-hundred.md), one fibre per place. The start on the hand fibre and both candidate endpoints are given. The CT method fits ten related forward paths on a plane defined by those three points and nearby planes. It compares how closely each path approaches the two marks. The optional visible trace is one central run. The strong call uses all ten. No endpoint constrains the path to finish there. [The ranking](rank.py) combines support for the OneSheet choice with its rounded distances and agreement. The label file is unnecessary in field use.

This was a frozen reanalysis of a **public** benchmark. The published OneSheet table includes labels. The extractor kept only the site ID, chosen mark, distances and agreement. We committed [prediction and queue digests](https://github.com/waleed2247/papyrus-ridge-tracer/commit/b1f642206e3cf1776b77cf03935e340d524f3cf5) before opening the separate key or inspecting outcome fields. The original authors did not supervise this evaluation. The post-lock import-path fix for a clean checkout leaves all prediction and queue hashes unchanged.

The scan is PHerc. 139, 20260102150214. Ridge used 4.798 µm sections and OneSheet's published calls used a 9.596 µm working scale. The trial selected cases where the reference could separate the marks. VOLUTA has used fibres. The marks, start and reference are related. This cannot rank the two unrollings or prove correct physical continuity, writing-face placement, area recovered or saved labour. A tool can hit a mark via the wrong sheet.

## Cost and credit

The first CPU run read 1,361 chunks (2.66 GiB) in 109 s with 14 workers, resampled the sections in about 34 s and spent 99.5 s tracing including local file I/O. Total about 2.43 s/site before packaging, excluding OneSheet, installation and human review. A replay from cached chunks reproduced all CT prediction and ranking digests. Hardware and network affect timings.

Thanks to [Pray Apostel, OneSheet](https://github.com/praysimanjuntak/onesheet) for the independent comparison, site selection, endpoint key and published results, [AndreasHad](https://github.com/AndreasHad04/) for the original contact test and [VOLUTA PHerc. 139](https://github.com/AndreasHad04/pherc139-unrolled) ([viewer repository](https://github.com/AndreasHad04/pherc139) · [interactive site](https://andreashad04.github.io/pherc139/)), and [Abd Elilah Tauil](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair) for spiral-fit-repair and the disagreement catalogue. The twelve earlier contacts were deliberately chosen where AndreasHad's own turns lost the fibre.

CT and hand annotations from the [Vesuvius Challenge team](https://scrollprize.org/data), G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*. Oblique sections are reoriented and contrast adjusted. Derived measurements and imagery under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Original code under the repository MIT licence. No raw CT or reference paths in this folder.
