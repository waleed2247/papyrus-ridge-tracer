# Check the boundary before repairing a surface

**PHerc. 814 · Papyrus Ridge · Waleed (@waleed2247) · 28 December 2026**

[**Download the interactive inspector**](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/boundary/PHerc814-Boundary-Inspector.html) · [Operator code](source/) · [External review](OBSERVATIONS.md) · [Offline reproduction](#reproduce-the-study)

A repair can preserve every measured vertex and still inherit a misplaced edge. This read-only tool shows an unwrapper where to inspect the two rings around a proposed repair. It uses the 9.362 µm scan alone to flag a dark trough between brighter bands. A separate 2.399 µm acquisition tests whether the signal repeats. **A trough alone cannot identify the correct sheet or writing face.**

## Try the inspector in two minutes

1. Save the [HTML file](PHerc814-Boundary-Inspector.html) and open it locally in a desktop browser. If you see source code, use **Save as** and keep the .html extension. No install or network connection is needed to view the examples.
2. On **U01**, select a Dark or Dip square. Toggle the marker and move the depth cursor. Compare the section with the profile and note the source XYZ. Purple indicates unavailable samples.
3. Switch to **U11**, the only tile given REVIEW. The detector missed 20 of 28 comparison troughs there. Inspect unflagged points too.
4. Check both joins and the intended face through adjacent CT slices in your unwrapper. HOLD means stop and inspect. REVIEW still requires human judgment. The tool never moves the mesh.

![Native CT sections and depth profiles for a corroborated warning on U01 and a missed trough on U11](sections.svg)

These are the first matching examples in row-major order on the two selected tiles. [Recreate the chart](plot_sections.py) from the archived measurements. The inspector shows the native scan only.

## What repeated across scans?

We fixed each method locally before selecting its new regions, then locked native predictions before acquiring comparison CT. Each trial used 16 disjoint windows, with 72 observed vertices around each masked 7 × 7 interior. Both draws used the same four mesh families on one scroll. Neighbouring points are correlated.

**Trial 1 failed.** The [original rule](PLAN.md) could compare only 875 of 1,152 positions. Of 112 assessable warnings, 111 repeated, but it found just 111 of 332 comparison troughs and held every tile. [First trial by tile](trial1-tiles.csv)

**Trial 2 identified useful inspection points.** We used trial 1 for development and [froze the revised rule](REPLICATION.md) before selecting 16 further windows. It accepts incomplete profiles only under explicit coverage requirements and adds an intensity-drop warning.

| Trial 2 result | Count | Rate |
|---|---:|---:|
| Positions measurable in both scans | 1,137 / 1,152 | 98.7% |
| Assessable warnings with a comparison trough | 290 / 320 | 90.6% |
| Other measurable positions with a comparison trough | 179 / 817 | 21.9% |
| Comparison troughs located by the warnings | 290 / 469 | 61.8% |
| Whole tiles placed on hold | 15 / 16 | 93.8% |

Three of 323 warnings lacked a usable comparison. The warning group had a higher trough rate on all 16 tiles. The mean difference was 67.6 percentage points with each tile weighted equally. The point test passed. **The whole-tile test failed** its 75% ceiling. Use the display to prioritize inspection and retain human control of repair decisions.

On the same 911 fully observed positions in trial 2, sensitivity rose from 38.7% to 59.7% and precision fell from 95.4% to 90.2%. The revised rule found 78 more troughs in aggregate and produced 17 additional unmatched warnings. F1 rose from 0.551 to 0.718. These figures describe scan agreement. Neither scan supplies ground truth for a misplaced mesh.

[By tile](tiles.csv) · [All vertices](vertices.csv) · [Scoring details](results.json)

## What did a person see?

An external reviewer inspected eight marked sections with the **trial 1** categories withheld. The reviewer identified gaps at two of four flagged points and zero of four unflagged points. One flagged point and two unflagged points were on edges. The remaining three were on material. [Anonymous results and limitations](OBSERVATIONS.md)

The small, balanced review used the same comparison scan. It cannot establish accuracy for the revised check. No time savings, independently accepted repairs or improvements in reading have been measured.

## Reproduce the study

For a new site, start with the [read-only operator](source/). For offline replay download these three archives to one empty directory. They expand into different parts of the same boundary814 folder.

| Download | Contents |
|---|---|
| [PHerc814-Boundary-Check.zip](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/boundary/PHerc814-Boundary-Check.zip) | Code, native inputs, locked predictions, viewers and score tables |
| [trial1-comparison.zip](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/boundary/trial1-comparison.zip) | First comparison scan samples and profiles |
| [trial2-comparison.zip](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/boundary/trial2-comparison.zip) | Second comparison scan samples and profiles |

Use Python 3.12 in a fresh environment. After installing dependencies, all checks run on CPU offline.

```sh
python -m zipfile -e PHerc814-Boundary-Check.zip .
python -m zipfile -e trial1-comparison.zip .
python -m zipfile -e trial2-comparison.zip .
cd boundary814
python -B verify_files.py
python -m pip install -r requirements.txt
python -B check_operator.py
python -B replay.py
python -B replay2.py
```

See REPLAY.md in the extracted folder for the numerical checks, source-block ledger, registration and prior-use exclusions. The [method digests](FROZEN.sha256) are relative to the extracted folder. Local records give the order of work without third-party timestamps. The [release checksums](SHA256SUMS) cover the downloads and the files in this directory. To regenerate the figure from this directory after extracting all archives, run `python -B plot_sections.py boundary814 sections.svg`.

[Papyrus Ridge and Surface Studio](../../../continuation/patch_fill/) · [Why we kept the geometric fit](../paired/) · [Source data and credits](https://scrollprize.org/data#how-to-cite)

AI-assisted implementation and numerical checks. Original code is [MIT licensed](LICENSE). Scan data and derivatives are credited to Giorgio Angelotti et al., the Vesuvius Challenge and contributing segmenters under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
