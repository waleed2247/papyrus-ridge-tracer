# Edit a CT line or measure correction time

## Standalone editor

[Download the single-section R001 example](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/bridge332/PHerc332-Editor.html) and open the saved HTML locally in a browser. If your browser shows source, use Save As and open the downloaded file. No login or network is needed after download. The view is an oblique section between two public Sheetstack guides. Their sheet identity is uncertain. Adapted CT by Angelotti et al., Vesuvius Challenge – CT Scans of Herculaneum Papyri, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The image has been rotated, resampled and contrast adjusted.

**Bring your own guides.** From a full checkout, use Python 3.12. Make a CSV named guides.csv with header x,y,z and 2–33 ordered native points on one sheet in scan 20251211183505. Guide spacing must be 16–1,100 native voxels and within 30° of the XY plane. Aim for about 0.6 mm. The displayed section spans approximately 0.85 mm across the chord.

    cd continuation/bridge332
    python -m pip install -r requirements.txt Pillow==13.0.0
    python local_editor.py guides.csv cache my-line.html

Open my-line.html. Inspect each section. Press Hide line to inspect the scan. To revise a suggestion, click on the band you want to follow. The first click replaces that section with straight segments through the point. Add points around bends. Undo a misplaced point or restore the suggestion. If a CT fit lacked support the editor identifies the straight fallback. Only confirm a section if the line is defensible. Save XYZ trace exports an ordered CSV once every section is confirmed. All original guides are preserved. Unchanged sections retain their initial sampling. Edited sections contain the manual vertices. No mesh is overwritten.

## Timed pilot for a coordinator

[Read the prespecified plan](https://github.com/waleed2247/papyrus-ridge-tracer/blob/65d2211c4b36f850b5c9f4a8ae9434a1ab7e10be/continuation/bridge332/CLOCK.md). The metric is reference-matching line millimetres per timed hour. We do not measure area, ink, full unwrapping speed or the time required to place the five initial guides.

After installing the same dependencies, obtain the public PHerc. 332 [slice paths](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md) under the [applicable terms](https://dl.ash2txt.org/LICENSE.txt). Keep annotations, keys, logs and any operator identifiers local.

    python acquire.py labels
    python clockbuild.py labels cache study
    python -m unittest discover -s .

The builder uses 136 public level-2 chunks in this run. The two HTML files are for different people. Neither contains the hidden reference interiors, answer key, method names or past results. The shape of a suggestion can still reveal the method. Keep both keys away from operators. Do not have one person complete both orders. Both instruments apply the same manual editing rule after the initial suggestion. A second operator gets the opposite start on the same windows. No CT fallback was needed during packet generation.

| Instrument | SHA-256 of the complete HTML |
|---|---|
| PHerc332-Trace-1.html | 8fd9648ec82f6adecddd6ac383f98c6886b0d80f108439f1f7a49aed6564ca85 |
| PHerc332-Trace-2.html | 27858f1caaa8ae8d99fa8019d5b1da3becf1ce9c8abed4b64a9d4bd0c69be68e |

Ask each operator to work normally, with no results or reference feedback. Use one device and open their file in a browser. Two practice rounds precede the 24 scored rounds. The 90-second clock continues in the background. Rest between rounds. Save progress between rounds if needed. Local resume relies on the browser's file storage. A saved progress JSON can restore a session between rounds. An interruption during a timed round can record a timeout. Document interruptions, browser issues and incomplete tests separately.

Score the returned JSON locally against the matching key. Use a new output directory.

    python clockscore.py study/key-1.json Papyrus-Trace-Results.json operator-1

The scorer checks IDs and assignment balance, replays every edit and verifies the final coordinates. It returns summary.json, cases.csv and a native XYZ trace for every finished window including practice. Practice is excluded from rates. Hidden time is reported separately and included in elapsed time. The scorer flags a zero control rate as undefined for the relative target. Repeated samples from a single line can be correlated. Do not treat a single project participant as independent field adoption. The log checks consistency and cannot verify operator identity.

For the separate A/B preference study see [the internal review and its limitations](REVIEW.md).
