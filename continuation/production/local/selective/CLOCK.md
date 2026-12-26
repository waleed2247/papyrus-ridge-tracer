# Timed review of the three PHerc. 139 strips

This is a prospective operator pilot. No human timings are included. Use Python 3.10 or later and the standard library. Run `python -m unittest test_clock` for synthetic accounting tests.

**Question.** Given the same checked strip and CT, how much connected papyrus can an operator finish per hour from each starting surface? Compare resampled GrowPatch, selective correction and Udeme Ekanem's blend on A, C and D from the [matched comparison](PLAN.md). Keep these nine reviews separate from full-surface results.

## Coordinator

Recruit three operators and a separate CT adjudicator who have not seen the method comparisons. Agree on the same viewer, cache conditions, practice example and rules first. Keep the data local and follow the scan terms. Use anonymous slots only. Check that mesh metadata and TIFF tags contain no operator, directory or treatment identifiers before sharing.

Follow [the replay instructions](REPLAY.md) through scoring, then build the local copies and physical area weights.

```sh
python trial_meshes.py create "$PRED" "$W" "$SCRIPTS" TRIAL
```

This creates `TRIAL/areas.csv` with columns `surface,total_mm2` and one row per surface A, C, D. The amounts cover the original growth quads, excluding the checked strip. Keep each scoring.npz with the coordinator until independent review. Each `TRIAL/{A,C,D}/{growpatch,selective,blend}/` holds x.tif, y.tif, z.tif and meta.json in the same registered frame and resolution.

```sh
python review_clock.py prepare TRIAL STUDY
```

Keep the first allocation and retain `STUDY/key.csv` privately. Randomly permuted Latin squares give each operator every method and surface exactly once. Every method appears once per surface and once per period. This balances order positions. Three operators cannot balance every carryover effect. Give each operator only their own R1, R2 or R3 packet, the script and the instructions below. Random codes conceal labels, though someone may recognize geometry.

## Operator

Have PHerc. 139 scan 20250728140407 at L0 (9.362 µm) ready. Leave the packet's inputs unopened. Substitute your slot for R1.

```sh
python review_clock.py run R1
```

Press Enter when ready for each task. Open the printed TIFXYZ folder in the viewer. Follow the checked left strip across the extension on CT. The first 40 of the original 360 columns form the checked strip. On the dense grid keep columns zero through `39 × k` fixed, where `k = (dense width − 1) / 359`. Keep the registration and grid dimensions.

Make any necessary corrections. Save the finished XYZ and metadata in that same printed folder. Leave the copy as supplied if you accept every point. Type `done` after saving and checking the result. If you cannot finish reliably, preserve the best available copy and type `uncertain`. Return the packet intact, without other logs, names or identifying tags. Never overwrite the inputs.

The clock includes copying, loading the mesh, checking, rejecting, undoing, correcting, saving, interruptions and the response. Between-task breaks, precomputation, CT staging and independent scoring are excluded. Do not suspend the computer. If a session breaks, keep it and report the interruption. No restart, best-of choice or partial-session rate is allowed.

## Independent decision and report

Return each operator's final folder to the corresponding original slot. The coordinator runs the following command and provides only BLIND, CT and the common scoring grids to the adjudicator.

```sh
python review_clock.py handoff STUDY BLIND
```

Inspect each final mesh on CT without method names, timings or operator decisions. Check the original grid, alignment and unchanged seed. Review sheet continuity, including contacts and split layers. On the original 16 × 320 growth grid, credit only quads with all four corners independently confirmed on the intended sheet and connected by shared edges to the first growth column. Use the original physical quad areas, with two triangles per quad. Ambiguous locations earn no credit. Retain the decision masks privately. Automatic distance scores cannot stand in for this reading.

Give the assessor the corresponding `TRIAL/<surface>/scoring.npz` files with the original XYZ sampling points, area weights and checked strip. For each verified task, enter `verified` in the independent_ct column of `BLIND/areas.csv`, leaving connected_mm2 blank. Supply a single-plane integer `BLIND/<code>.tif` mask in row and column order, 16 rows by 320 columns, with 1 for a site independently confirmed in CT and 0 for every other site. The reference grid identifies where to inspect. Proximity alone cannot establish a correct site. For unjudgeable results enter `unresolved` and 0 with no mask. Preserve all nine rows, codes and hashes. The coordinator runs both steps below. The first checks geometry and fills in the area column from the masks (using the scientific Python dependencies in the replay instructions).

```sh
python trial_meshes.py decide TRIAL BLIND
python review_clock.py report STUDY BLIND
```

Each method's rate is 3,600 times the sum of credited mm² divided by all elapsed seconds. Uncertain operator responses and unresolved judgments earn zero and cost their full time. Report all methods and refusals. The script checks roster balance, file hashes, positive durations and area limits. It cannot establish assessor independence, valid geometry or honest timing on its own. The pilot measures the review stage on three related strips. It cannot establish whole-scroll productivity or unique area recovered.
