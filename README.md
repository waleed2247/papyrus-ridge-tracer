# Papyrus Ridge

Papyrus Ridge proposes local repairs to the 3D surfaces used to unwrap Herculaneum scrolls. Give it two intact rings of mesh points around a gap or a suspect patch. Inspect the joins in CT, then save a separate copy or discard the proposal.

**[Try the Paris 4 demo](continuation/patch_fill/README.md#surface-studio)** · [Visual brief (PDF)](continuation/patch_fill/Papyrus-Ridge-Brief.pdf) · [Reproduce the benchmark](continuation/patch_fill/README.md#reproduce)

## Does it work?

On 10,539 patches from two scrolls, **Ridge passed 70.9% (7,468)** and [Volume Cartographer’s optional inpainting kernel](continuation/patch_fill/VILLA_BASELINE.md) **passed 13.9% (1,470)**.

We hid the central 7 × 7 square of each patch. Both methods saw the same 72 boundary points, with no centre guide or CT input. A pass required **all 49 hidden vertices** to land within **38 µm** of their original 3D positions.

[![Each 11 × 11 window has a hidden 7 × 7 centre. On Paris 4, Ridge passed 1,927 of 3,048 patches versus 558 for inpainting. On PHerc. 1667, Ridge passed 5,541 of 7,491 versus 912.](continuation/patch_fill/benchmark.svg)](continuation/patch_fill/README.md#what-the-comparison-measures)

In the paired comparison, Ridge passed 6,224 patches that inpainting missed. The reverse happened on 226 patches. [Inspect the largest losses in CT](continuation/patch_fill/README.md#where-the-mesh-score-fails).

We fitted Ridge on three Paris 4 segments and tested on seven other segments and one interior region of PHerc. 1667. Nearby patches are correlated. Even a perfect reconstruction can follow a misplaced reference mesh, so check the writing face in CT.

[Study plan](continuation/patch_fill/PLAN.md) · [Prediction hashes](continuation/patch_fill/lock.json) · [Scores and additional baselines](continuation/patch_fill/results.json) · [Rebuild the chart](continuation/patch_fill/benchmark_figure.py)

## Does it solve real problems?

**Six disputed sites on PHerc. 139.** The developer of spiral-fit-repair compared the proposed surfaces against CT. He preferred Ridge at sites 1, 2 and 5. Site 6 still drifts, site 3 needs a redraw and site 4 crosses a gap at the bend. The originals remain unchanged. [See all six outcomes and the site 4 CT replay](trials/PHerc139-six/). A [separate study of 100 markers](trials/PHerc139.md) shows why even a smooth proposal may need rejection.

**An existing gap on Paris 4.** At row 206, column 1196, Ridge proposed a fill for one missing point while preserving the other 120. Its true position is unknown. Ridge refused 11 isolated gaps on PHerc. 1667 because the existing mesh spacing was too uneven. [See the gap survey and refusals](continuation/patch_fill/FIELD.md).

[**Download the Paris 4 CT comparison**](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/patch_fill/real-gap.html) and open the HTML locally. Hide the outlines, trace the band through the three slices, then turn the outlines on to check both joins.

**Suspect boundaries on PHerc. 814.** The [boundary inspector](trials/PHerc814/boundary/) flags points to check before filling a gap. A second scan showed intensity troughs at 290 of 320 assessable warnings. The tool missed 179 troughs and put 15 of 16 windows on hold. [Compare real gaps with matched controls](trials/PHerc814/paired/) to see how a better CT match can lead to a worse repair.

## Does anyone else find it useful?

OneSheet used Ridge’s cases to test its own tracing methods. External checks cover tracing, boundary review and proposed repairs. The reconstruction benchmark still awaits independent replication, and we have yet to measure operator time saved or additional text read.

| Independent work | What it showed |
| --- | --- |
| [Abd Elilah reviewed six Ridge proposals](trials/PHerc139-six/) | These were selected cases with the methods visible. The review used Claude Code and our analysis used Codex. The results record preferences and failure modes. No gain in readability or operator time has been measured. |
| [OneSheet rebuilt 28 PHerc. 139 extensions](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/docs/unwrapping.md#L90-L110) | On a separate set of [40 Ridge walks](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/docs/unwrapping.md#forty-walks-that-anonymouscat-drew), the developer reproduced all 40 path lengths to within one voxel. OneSheet reached 2 mm on 10 walks and Ridge on 6. |
| [AndreasHad04 tested neighbouring turns on PHerc. 139](trials/PHerc139-neighbour-ranking/) | Andreas found roughly half of 27 published defects in the highest-ranked 11% of windows. Our replay placed 15/27 there, including 1/5 without a nearby mark. A tear outranked a known jump. [Download the interactive ranking](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc139-neighbour-ranking/PHerc139-Neighbour-Ranking.html) and open it locally. |
| [AndreasHad scored 12 blind contact cases](continuation/contact139/README.md) | On deliberately difficult starts, only 2 of 12 Ridge patches stayed within 4.5 voxels of a hand-traced fibre for 2 mm. |
| [An external reviewer inspected eight PHerc. 814 points](trials/PHerc814/boundary/OBSERVATIONS.md) | With the first trial’s warning labels hidden, the reviewer saw gaps at 2 of 4 flagged points and 0 of 4 unflagged points. This small check predates the revised detector. |

**Try it in your workflow**

- [Review a spiral-fit-repair marker in CT](continuation/patch_fill/neighbours/fieldkit/). Of 197 PHerc. 139 marker entries, 104 had complete, distinct windows and both neighbouring windings. All 104 stayed on hold. Ten had two candidate ends worth tracing. [Try place 290](continuation/patch_fill/neighbours/ENDPOINTS.md).
- [Check both neighbouring turns](continuation/patch_fill/neighbours/) on PHerc. 139 or 1667. This read-only prototype reproduced all six earlier proposals and held all six for CT review, including the three preferred by the developer.
- [Surface Studio](continuation/patch_fill/README.md#surface-studio) recomputes the Paris 4 example offline and checks its hash. On supported live meshes it saves a separate TIFXYZ after review.
- [Review a GrowPatch surface](continuation/production/local/native/) in VC3D or [check an extension with OneSheet](continuation/ONESHEET.md).
- [Inspect CT Mend and Gapfill on PHerc. 814](trials/CT-Mend.md). Our replay shows why the tools’ contours can diverge in one view and nearly coincide in another.

[Report an accepted, revised or rejected repair](continuation/patch_fill/FIELD.md#independent-field-reports-wanted) · [Research notes, tracing tools and earlier results](RESEARCH.md)

---

Waleed ([@waleed2247](https://github.com/waleed2247)) · AI-assisted development, evaluation and documentation · [MIT software licence](LICENSE) · [CC BY-NC 4.0 data, fitted maps and credits](continuation/patch_fill/README.md#credit) · [Trial sources and terms](trials/README.md#sources-and-terms)
