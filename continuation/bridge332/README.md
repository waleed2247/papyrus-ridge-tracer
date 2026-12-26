# PHerc. 332 • Place fewer guide points on a papyrus line

**When should an unwrapper follow CT, and when is straight interpolation enough?** On short intervals between nearby guide points, the scan can pull the path off course. Papyrus Ridge uses CT when the endpoints are farther than 135 native voxels apart (0.324 mm) and straight interpolation at shorter distances. The operator can add an anchor at a troublesome bend and rerun the trace. The tool writes a new XYZ path. Original surfaces stay intact.

**Result on 102 additional windows from 51 public lines** — the mixed rule needed **163 simulated corrections**, against 191 using CT throughout and 224 using straight lines throughout. Five exact initial points per window bring the totals to 673, 701 and 734. These are idealized point counts. Human speed, correct writing face and accepted area remain unmeasured.

[Run it](#run-it) · [Result table](finalbudget.csv) · [Earlier failed test](#where-two-points-failed) · [Rebuild everything](REPLAY.md) · [Frozen comparison](CONFIRM.md)

## Edit a real trace

[Download a ready-to-use offline CT editor](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/bridge332/PHerc332-Editor.html) · [Use your own XYZ guides](PILOT.md) · [Timed pilot protocol](CLOCK.md)

Open the downloaded HTML in a browser. Check the orange trace against the scan, tap to correct bends and save the confirmed XYZ line. No installation is needed for the example. A generated file can cover up to 32 intervals.

One internal reviewer preferred the proposed strip alone in 150 of 152 paired images. The brightness and mesh density checks show how easily these methods can be distinguished. This is a visual preference result. [Read the review and controls](REVIEW.md) before using it.

## Run it

Clone the full repository. Run the commands below with Python 3.12 and a fresh virtual environment. The quick example downloads the Sheetstack geometry and 12 public CT chunks, about 70 MiB altogether. No labels, GPU or credentials required for this demo.

    cd continuation/bridge332
    python -m pip install -r requirements.txt Pillow==13.0.0
    python demo.py example cache

Open **example/review/review.html** locally. Compare the same three XY cuts in both surfaces. Toggle the lines off to see the scan. Use “Uncertain” when the layers cannot be separated. Save the CSV before closing. Keep example/review/key.csv with the coordinator for review with concealed method names. The elapsed counter includes idle time on the visible page. A/B order varies, though mesh smoothness may reveal the method. Review exposure is not manual correction time.

**Use your own XYZ guides on PHerc0332 scan 20251211183505.** Provide a CSV with the literal header x,y,z followed by ordered native voxel coordinates. Here are two example guides from R001. These are mask-positive endpoints with uncertain sheet identity. The line example and the surface example are distinct.

    printf 'x,y,z\n6244.5625,11629.75,5868.1875\n5971.375,11459.9375,5866.8125\n' > anchors.csv
    python confirm.py trace anchors.csv cache proposed.csv

Inspect the line in CT. To test a correction, insert a point on the same sheet between the existing rows and write a fresh output file. Keep spans near axial with modest spacing. The benchmark starts around 0.60 mm. The experimental command accepts CT chords up to 1,100 native voxels and rejects those steeper than 30° out of the XY plane. Short straight spans use no CT. The CSV stores an ordered line only. It does not certify a surface.

**For a separate TIFXYZ proposal**, open example/strips/R001.tifxyz in a viewer for this scan. To generate one between your own two near-axial anchors, use the following command. This earlier two-endpoint model has substantial failures. It does not use the later length rule.

    python bridge.py cache strip 6244.5625 11629.75 5868.1875 5971.375 11459.9375 5866.8125

Leave the original mesh in place. Check strip/report.json for refusal or low stability. Neither stability nor two matching endpoints establishes continuity. The exporter transports a central CT path laterally by up to about 192 µm on each side. Only the centreline was compared against the public traces. Inspect the edges before using any proposal.

## What changed in the guide test

[Protocol fixed before the F/G run](https://github.com/waleed2247/papyrus-ridge-tracer/blob/24aac5e703d363f243e4281f0247a257e36df5c8/continuation/bridge332/CONFIRM.md). Each 2.399 mm interval starts with five reference positions. A simulated operator bisects every failed span, using the exact reference midpoint. A span passes when the maximum sampled distance in both directions is ≤38 µm. Each comparison includes all 102 windows, 408 initial spans and 510 starting points.

| Method | Initial spans passing | Extra points | All points | Unresolved leaves |
|---|---:|---:|---:|---:|
| Straight throughout | 228 | 224 | 734 | 0 |
| Guided CT throughout | 264 | 191 | 701 | 0 |
| CT plus short straight corrections | 264 | **163** | **673** | 0 |

Against straight interpolation the length rule used fewer extra points in 48 windows, tied in 22 and used more in 32. Grouping by source line gives 32 wins, 7 ties and 12 losses. Against guided CT it won 24 windows, tied 71 and lost 7, or 23/23/5 by line. The preset target of at least 10% fewer **additional** points than both controls was met (27.2% and 14.7%). Counting initial points reduces the advantage to **8.3% and 4.0%**. The intervention is idealized. A human must still spot the mistake and place each point accurately.

[Production path replay](replay_chain.py) rebuilt 163 additions. Checking the concatenated paths separately gave 101/102 within tolerance. L31F reached 38.0023 µm. A diagnostic at 0.1-voxel spacing gave 37.9899 µm for that case. The sampling lattice changes when rescoring the full length. We keep this miss separate from the prespecified leaf test.

The length rule was developed after a [prior trial on D/E](budget.csv) where guided CT only saved two additions against straight interpolation (194 vs 196). The other CT controls needed 407 and 796, with 21 unresolved leaves for brightness alone. F/G occupy different intervals on the same lines. Sites can share anatomy and nearby CT. We have no cross-scroll confirmation or direct comparison with an operator running VC3D GrowPatch or Lasagna on these cases. The guides are simulated. All 51 public files record Lasagna optimization, so the densely stored control points cannot be equated to hand clicks.

## Where two points failed

![Whole-window performance of all four methods](results.svg)

[All 153 scores](manual.csv) · [Exact extra midpoint](mid.csv) · [Initial target](PLAN.md)

With only two endpoints we needed at least 77 complete passes and a lead over every control. We got 14. The strongest control, our earlier CT walk, got 8. The new method gained seven and lost one. One exact midpoint brought our count to 24 against 16. These are demanding full-window positional tests against the public slice paths. Avoid unreviewed two-point repairs.

## The first three Sheetstack sites

![Paired scan cross-sections and surface renders at the first three eligible sites](first-three.jpg)

At R001, the two cuts follow different sides of a dark gap. Even a clear discrepancy leaves the sheet choice open. The zero-offset images are narrow and too coarse to establish fibre continuity or legibility. Inspect the adjacent slices in the viewer. These are the first three sites in selection order.

[All 166 outcomes](delta.csv) · [Regenerate the complete viewer](REPLAY.md)

The [Sheetstack](https://github.com/brilliantnodes/sheetstack/tree/9e9e61e72201efe08045a73d6d4b9b3de830f5ba/pages) application generated 152 candidate strips, including 105 that agreed across two smoothing scales. It refused 14. Among exported strips, 125 differ from the raw Sheetstack centreline by more than 38 µm somewhere. No independent answer exists here in our trial. These are suggested alternatives, with zero confirmed recoveries counted. Measured predictor-only CPU wall time was 16.6 s total over 166 sites in this run, excluding download, sampling, baseline runs, export and human review.

## Credit and use

Scan credit correction to the initial plan. Scan 20251211183505 belongs to **Angelotti et al., Vesuvius Challenge – CT Scans of Herculaneum Papyri**, per the [official citation and license](https://scrollprize.org/data#how-to-cite). The legacy EduceLab-Scrolls citation in the frozen plan covers earlier DLS scans. The comparison image uses resampled and annotated scan views under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Thanks to Brilliant Nodes for Sheetstack, the Vesuvius Challenge team for the [51 reference paths](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md), and the VC3D developers. Source CT, reference JSON and input meshes are fetched separately and remain subject to their original terms. MIT applies to Papyrus Ridge code. AI-assisted development with OpenAI Codex.
