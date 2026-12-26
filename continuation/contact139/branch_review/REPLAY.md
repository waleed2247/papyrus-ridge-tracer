# Rebuild the PHerc. 139 branch review

## Reproduce the benchmark

Run from this directory in a full repository checkout on 64-bit Linux with Python 3.12, curl and Bash. Budget about 5 GiB of free space and 2.66 GiB of CT traffic. No GPU, private patches, tokens or OneSheet installation are required. The script uses [OneSheet at b3153335](https://github.com/praysimanjuntak/onesheet/tree/b31533357aa4cba115859fa6005002cdd0aab821) for its public CSV, decisions, and separate scoring key. It does not refit all 100 OneSheet surfaces.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
W=$(mktemp -d)
bash replay.sh "$W"
```

Open **review.html** in the output directory. Its 29 tasks are the first 20 accepted OneSheet calls in risk order and the 9 strong CT suggestions on unresolved cases. Filter with the dropdown. The CT trace is off initially. Use it, the five sections and zoom to check continuity between P and a mark. A is VOLUTA and B is spiral-fit-repair. Export CSV gives unscaled XYZ in scan 20260102150214, including both original marks and any explicit human choice. Uncertain and unanswered choices have blank chosen coordinates. Progress is browser-local when storage is available. Export before moving the file. A copied CSV may need place IDs imported as text to preserve zeros.

Generate the full review, including missed errors and abstentions, with the same environment.

```sh
python field.py render "$W/hundred.csv" "$W" "$W/ct.json" "$W/all.html" --observed "$W/observed.csv"
```

The separate readers folder contains ten [timed trial](TRIAL.md) assignments. Do not show the answers or the field file to prospective trial readers.

## Checks and provenance

The [original plan](PLAN.md) and [lock](lock.json) cover inputs, method, observations and ranked predictions. The replay checks the CT manifest, calls and traces, observed OneSheet fields, queue order and complete score report. It re-downloads public sources and uses only the four allowed columns from the published OneSheet results in ranking. It reads the fibre key only after verifying the queue digest. Use a new workspace for each run. To reuse an existing CT cache, link its chunks directory into the new workspace before running. Investigate any mismatch. Do not weaken the lock to accept drift.

The underlying walker lives in [ct_route/trace.py](../../production/transfer/divergence/ct_route/trace.py). A clean-checkout import path was corrected after the freeze. The walker and numeric settings are unchanged. The field viewer checks the same fitted sections. The central line is a single illustrative trace which may be misleading even when the strong vote is correct.

## Use your own places

This adapter targets short branches from the **same scan only**. For example, a new short list for OneSheet's `--places` can be reviewed directly. Supply a CSV headed `place,mark,z,y,x`, with a numeric ID of up to eight digits and exactly three rows per place. Mark values are `P`, `AndreasHad04`, and `Abd Elilah`. Use the full-resolution **2.399 µm** grid, scan 20260102150214. The chart starts 24 level-one pixels behind P, extends about 1.32 mm ahead and covers about ±0.384 mm across the midpoint bearing. Degenerate or oversized charts stop the run. Keep the scan identity and units with the source files. Do not use coordinates from the 9.362 µm scan.

```sh
P=/absolute/path/to/places.csv
D=$(mktemp -d)
python sections.py "$P" "$D" --custom
python branch.py "$P" "$D" "$D/ct.json" --custom
python field.py render "$P" "$D" "$D/ct.json" "$D/ct-only.html"
```

To include existing OneSheet calls set O to the directory containing answers.csv and the corresponding place_ID.tifxyz folders from the same run. Leave all files together. For a fresh OneSheet run use [follow_sheet.py](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/src/winding/follow_sheet.py) with the same scan URL, `--places` and its own dependencies including numcodecs. The adapter checks the TIFXYZ centre against P and both reported mark distances against the interpolated TIFXYZ before using agreement metadata. A different scan can still have similar coordinates. Always check the scan ID yourself.

```sh
O=/absolute/path/to/onesheet-output
python field.py observable "$P" "$O/answers.csv" "$O" "$D/actual.csv"
python field.py render "$P" "$D" "$D/ct.json" "$D/paired.html" --observed "$D/actual.csv"
```

We also ran unmodified OneSheet on the first two places in the benchmark. Place 001 chose spiral-fit-repair. Place 002 declined. Both decisions, the four rounded distances and the two agreement values matched the published rows. Both imported using their TIFXYZ outputs, and custom-mode CT predictions matched the locked ones. The two cases check interoperability only.

Use derived views under the [source data terms](https://scrollprize.org/data). Keep local downloads and study logs out of git.
