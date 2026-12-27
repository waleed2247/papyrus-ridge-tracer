# When nine paths agree and the fibre goes elsewhere

[OneSheet’s 100 places](https://github.com/praysimanjuntak/onesheet/blob/ce98ad22864f1a80e3d0bfd6961d1015787b5532/docs/unwrapping.md#a-referee-between-two-unrollings) · [Transfer plan](https://github.com/waleed2247/papyrus-ridge-tracer/commit/c9b333ecf388e869b858aec8a3179c18f685b31f) · [Predictions locked before scoring](https://github.com/waleed2247/papyrus-ridge-tracer/commit/267c0a24ad0c8502daad6f7d74c7a4b2b6ffa67f) · [Per-place calls](transfer_calls.csv) · [Full counts](transfer_results.json)

## OneSheet 081 is PHerc. 139 place 1753

Pray Apostel asked why both methods missed 081. The orange path follows a bright band up towards VOLUTA. Nine of ten Ridge paths supported that mark, and the queue ranked the case **59th of 62** for review. Our ten paths come from just five nearby sections at two smoothing levels. They can share the same error.

![An oblique PHerc. 139 CT section and a graph of the hand fibre’s distance outside the sampled slab](case081.png)

I reconstructed the point on the [team’s hand-traced fibre](https://dl.ash2txt.org/other/annotators/0139_fibers/lt_20260903T061642538_000048.json) that generated the start in [OneSheet’s draw](https://github.com/praysimanjuntak/onesheet/blob/b31533357aa4cba115859fa6005002cdd0aab821/src/winding/plans/follow-hundred/draw100.py). In the native scan the fibre first moves beyond the outer walk centres after about 0.15 mm of travel and beyond the CT slab at about 0.38 mm. At the sample used for the answer, 1.03 mm along the fibre, it lies **192 µm from the central plane**. Even the edge of our CT slab reaches only 58 µm. The displayed walk cannot see that sample.

After applying the [team’s r2 transform](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/transforms/20260102150214-to-20250728140407-r2/fit/transform.json), the sample projects **26.6 µm from Abd Elilah’s mark and 70.7 µm from AndreasHad’s** along the axis between the marks. Its offset perpendicular to that axis is 215.3 µm. These are components in a different frame from the native viewing plane. The sample satisfies OneSheet’s published criteria. **081 stays a miss.** This explains a blind spot in our evidence. The fibre can leave the view while the sheet continues. We cannot locate a sheet jump or diagnose OneSheet’s internal failure from this view.

### Could that distance alone explain the miss?

No. In a **post hoc control across the hundred**, the deciding fibre sample lies beyond the 57.576 µm half-width of the Ridge slab in 84 cases. That includes both Ridge misses, but also **26 of 35 correct Ridge calls**. Five correct calls have even larger offsets than 081. The common failure mode worth investigating is several nearby walks tracking the same bright band without checking continuity in depth. We have not established that this happened at any specific crossing.

| Original decisions | Key sample inside Ridge slab | Key sample beyond Ridge slab |
|---|---:|---:|
| Ridge match / miss / open | 9 / 0 / 7 | 26 / 2 / 56 |
| OneSheet match / miss / open | 13 / 0 / 3 | 41 / 8 / 35 |

The slab belongs to Ridge. OneSheet uses different geometry. The offset requires the hand fibre and cannot be used to rank unlabelled cases. It was never an input to the predictions. The annotation can leave the plane even when the surface is correct.

PHerc. 1451 place 8 belongs to an [earlier scan review](../../production/transfer/divergence/ct_route/README.md). It contributes no new row to the test below.

## Additional places from Abd Elilah

[Abd Elilah’s 94 public comparisons](https://tauil-abd-elilah.github.io/spiral-fit-repair/places/places_fibres_through_P.csv) share 16 ordered endpoint pairs with the hundred. All 16 fibre labels agree, and 15 share a fibre ID. Every shared pair has a different P. We removed all 16. The test uses the catalogue P on the original scan for each of the remaining 78 rows. This differs from a start sampled along a hand fibre. The public file contains the key, so this is a prespecified reanalysis. Some sites are close together or share a fibre.

**Keep the fixed view for review.** It matched 13 of 15 calls and left 63 of 78 open. Its two misses were PHerc. 139 places 3575 and 3909. The long view added six calls on 139, five correct. On 1451, all three additional calls missed. The pooled gain of five matches for four errors does not justify applying changes automatically.

| Scan and view | Rows | Matches | Errors | Open | Always VOLUTA on called rows | Always spiral-fit-repair on called rows |
|---|---:|---:|---:|---:|---:|---:|
| 139 fixed | 57 | 11 | 2 | 44 | 7 | 6 |
| 1451 fixed | 21 | 2 | 0 | 19 | 1 | 1 |
| Both fixed | 78 | 13 | 2 | 63 | 8 | 7 |
| 139 longer | 57 | 16 | 3 | 38 | 9 | 10 |
| 1451 longer | 21 | 2 | 3 | 16 | 4 | 1 |
| Both longer | 78 | 18 | 6 | 54 | 13 | 11 |

The fixed view beat either constant choice on its answered subset on each scroll, satisfying the primary criterion. The 1451 comparison rests on just **two calls**. Always choosing VOLUTA across all 78 would match 44 and always choosing spiral-fit-repair would match 34. Those baselines answer every case. The longer view cleared the secondary target by one. Its four new errors were 139 place 970 and 1451 places 39, 689 and 712. Removing three duplicate pairs changes only the open counts, from 63 to 60 and from 54 to 51.

The original view could frame 53 rows. The longer view extended the longitudinal sampling only for the 24 over-length rows. Place 36 in 1451 failed the original frame’s cross-product check and remained unresolved. Rerunning the original hundred reproduced the CT predictions, queue and score report byte for byte. The original fixed implementation reproduced all 53 eligible fits exactly, including section hashes, votes and central paths. The scan source and dimensions were changed for 1451.

## How this fits with OneSheet

In the [original hundred](README.md#result-at-100-places), keeping OneSheet’s 62 answers and using strong Ridge suggestions only where it declined would give **62 matches, 9 errors and 29 open**. The first 20 checks among the original 62 catch 5 of 8 errors. The ninth error is one of the nine extras. Queue hits are opportunities to check a decision. We have no measured correction rate from them. No OneSheet run is included for the 78 additional rows.

## Reproduce

Run from this directory in a full checkout with Python 3.12, Bash and curl. Use the environment from [REPLAY.md](REPLAY.md). Allow approximately 2 GiB of traffic for the transfer alone. CT data, reference annotations and participant logs stay outside the repository.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s .
W=$(mktemp -d)
bash transfer_replay.sh "$W"
```

The draw reads only IDs from the public comparison file, then removes shared pairs and checks both triplet hashes. The predictor uses those triplets and CT alone. Scoring requires both CT manifests and all predictions to match [the lock](transfer_lock.json). The CSV uses the original catalogue IDs. Join on scroll **and** place. A value of `none` means abstention. Evidence is signed toward VOLUTA for positive values and is uncalibrated. Supporting paths are correlated. No release changes the selection rule used for a standard review.

To rebuild the 081 figure after the transfer, add the following commands. This separate diagnostic uses the hand fibre only after the original prediction.

```sh
python -m pip install matplotlib==3.10.8
F=lt_20260903T061642538_000048.json
curl -fsSL "https://dl.ash2txt.org/other/annotators/0139_fibers/$F" -o "$W/$F"
curl -fsSL https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/transforms/20260102150214-to-20250728140407-r2/fit/transform.json -o "$W/r2.json"
python case081.py "$W"
awk -F, 'NR==1 || $1=="081"' "$W/hundred.csv" > "$W/081.csv"
python sections.py "$W/081.csv" "$W/one" --custom
python plot081.py "$W" "$W/one" "$W/081.png"
```

For the exploratory control, set `H` to the directory containing the verified [hundred replay](REPLAY.md), and run `python plane_audit.py "$H" "$W/fibres" "$W"`. This downloads the 100 public fibres. For each, find a unique four-voxel grid sample whose reconstructed start in either direction lies within half a native voxel of P. An initial attempt to match rounded coordinates exactly missed 14 cases. The largest start residual under the final check was 0.093 native voxels or less. After registration all 100 samples satisfied the original side criteria, with perpendicular offsets within 0.05 coarse voxels of the tabulated values. The local offsets.csv SHA-256 was `cdc65435f8159f3ba4c6b0a0b0e45b73b112de041f51df920645486df3d4b536`. This diagnostic uses the original labels and is separate from the frozen transfer.

Thanks to [Abd Elilah Tauil](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair) for the catalogue and comparison set, [Pray Apostel](https://github.com/praysimanjuntak/onesheet) for OneSheet and the 081 question, and [AndreasHad](https://github.com/AndreasHad04) for [VOLUTA 139](https://github.com/AndreasHad04/pherc139-unrolled) and [VOLUTA 1451](https://github.com/AndreasHad04/voluta-pherc1451). CT and fibre data from the [Vesuvius Challenge team](https://scrollprize.org/data), G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*. The oblique section is reoriented, resampled and contrast adjusted. Derived imagery and measurements under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Original code under the repository MIT licence.
