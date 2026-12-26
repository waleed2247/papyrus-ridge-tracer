# Reproduce the referral tests

## Public table check

Run from this directory with Python 3.12. Use fresh output paths. The first block uses only the standard library and the published case rows.

```sh
WORK=$(mktemp -d)
EXT="$WORK/extension-check.json"
curl --fail --location https://raw.githubusercontent.com/praysimanjuntak/onesheet/e331824c83db1f1f7a87b40afae6cfd376804dfb/results/extension-check.json -o "$EXT"
python rescue.py "$EXT" "$WORK/original"
cmp cases.csv "$WORK/original/cases.csv"
cmp summary.csv "$WORK/original/summary.csv"
```

The checker verifies the OneSheet file hash and joins every ID to [the original cutter and failure table](../../../onesheet.csv). For screening decisions, 1 means referred. The `distinct` subset uses the [pre-existing duplicate convention](../REVIEW_TILES.md). The [grouped queue](review_queue.csv) instead keeps all referrals, including those on wider approved strips.

## CT, fiber and cutter replay

Keep `EXT` absolute. Complete the [coverage replay](../README.md#reproduce) through the support maps using the pinned benchmark environment. Return to this directory with absolute `UP`, `WORK`, `CASES`, `PRED`, `CACHE` and `MAPS` paths from that replay. The CT cache is `$WORK/ct`. The fiber cache is `$CACHE`. Three additional compressed fiber chunks have pinned hashes. Both stress scripts accept `--offline` after the cache is populated.

```sh
python -m unittest discover -q
python rescue.py "$EXT" "$WORK/summary-replay" --maps "$MAPS"
cmp sensitivity.csv "$WORK/summary-replay/sensitivity.csv"
python queue_groups.py "$MAPS" "$EXT" "$WORK/review_queue.csv"
cmp review_queue.csv "$WORK/review_queue.csv"
python between_samples.py "$UP" "$CASES" "$PRED" "$CACHE" "$EXT" "$WORK/between_samples.csv"
cmp between_samples.csv "$WORK/between_samples.csv"
STRESS="$WORK/stress"
python stress_fits.py "$UP" "$CASES" "$WORK/ct" "$PRED" "$CACHE" "$STRESS"
cmp stress_fits.csv "$STRESS/stress_fits.csv"
KIT="$WORK/onesheet-clean.zip"
curl -fL https://github.com/praysimanjuntak/onesheet/releases/download/v0.19.0/onesheet-clean.zip -o "$KIT"
python cutter.py "$KIT" "$PRED" "$STRESS" "$WORK/cutter-cache" "$WORK/cutter.csv"
cmp cutter.csv "$WORK/cutter.csv"
python cutter_regions.py "$KIT" "$CASES" "$PRED" "$STRESS" "$WORK/cutter-cache" "$WORK/cutter_regions.csv"
cmp cutter_regions.csv "$WORK/cutter_regions.csv"
python alternate.py "$CASES" "$STRESS" "$EXT" "$WORK/alternate.csv"
cmp alternate.csv "$WORK/alternate.csv"
python spatial.py "$MAPS" "$STRESS" "$EXT" "$WORK/spatial.csv"
cmp spatial.csv "$WORK/spatial.csv"
```

The [original cutter archive](../../../ONESHEET.md#reproduce) is checked before importing it. Its reader samples 23,700 positions in the original and changed surfaces combined. We verify the ordered indices and both sampled arrays, then compare every original fit with its existing result. The 13 control fits were chosen by the existing eight-column pilot. The 39 unselected fits are correlated sensitivity tests. The spatial file leaves the alternate winding-dependent fields blank.

For [between-sample checks](between_samples.csv), exclude rows labeled `original` to count the 63 variants. Sum `failed` over rows with each of `baseline`, `review` or `review_seed` set to one for the respective failure counts. Radius sensitivity changes the site readout only, keeping the definition of a seed-reaching chain fixed.

## Obtain new winding measurements

```sh
python handoff.py "$STRESS" "$EXT" "$WORK/handoff_key.csv" "$WORK/PHerc139-Winding-Check.zip"
cmp handoff_key.csv "$WORK/handoff_key.csv"
```

The archive contains 52 grids grouped into the three original windows. It omits the key, predictions of failure and benchmark answers. The [assignment table](handoff_key.csv) is public. The archive is for independent computation on the same geometry, not a hidden benchmark. The included README explains how to use existing numbered tracks with OneSheet v0.20.0. Return one `linked/patches.csv` per window in a folder named for that window. Retain the original columns and include the integer `seen` count when available.

After receiving those files, set `RETURNED` to the parent of the three window folders. The following command requires a complete ID match and all 13 prior control decisions and agreement fractions to match. It reports results on the 39 changed fits separately. The [independent count and replay instructions](TRACKS.md#reproduce-the-tables) now cover all 39 changed fits and all 13 controls.

```sh
python returned.py "$RETURNED" "$EXT" "$WORK/returned.csv"
```
