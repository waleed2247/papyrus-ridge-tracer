# Guarded bridge experiment

Can we spend less inferred material on short fiber repairs? Guarded screens the same mask-only candidate list as [Repair](REPAIR.md). It keeps the first two stages of that method intact, including splitting thin contacts and reuniting labels along uninterrupted ridge chains.

**Recommendation.** Keep Repair as the default for continuity. On the eight Scroll 3 cubes, Guarded inferred 64.6% fewer voxels and slightly raised mean merge-penalized run length and voxel precision. Mean raw run length fell below the original connected components. Average merge events and splits increased relative to Repair. On the two held-out Scroll 5 cubes, neither method beat components on both run lengths. The filter is useful for examining the cost of interpolation. Its strict proposal vetoes did not establish safer fiber connectivity.

Across all 21 cubes Guarded accepted 3,717 of 23,821 proposals. It reduced inferred foreground from 2,602,278 to 926,361 voxels. Relative to Repair, reported voxel precision rose on all 21 cubes and merge-penalized run length rose on 14. Raw run length fell on 18 and tied on three. Guarded beat components on both run lengths on 15 of 21 cubes, compared with 18 of 21 for Repair.

## Selection

Every decision sees the same instance IDs from before bridge insertion. The first applicable rule determines the entry in `decisions.csv`. The zero-based proposal index refers to the original order from `match_tips`.

| Decision | Condition |
|---|---|
| `same_id` | Both tips already have the same instance ID. A new tube could fill gaps but would leave the two IDs united. |
| `too_long` | Straight-line tip separation exceeds 24 voxels. |
| `third_id` | At least one rounded centerline sample from Repair lands on an unrelated positive ID. |
| `accept` | The proposal passes all three checks. |

There is no rematching. Accepted pairs undergo the same label unions and radius-2.5 voxel interpolation as Repair. Existing foreground retains priority, followed by earlier accepted tubes. The centerline check does not cover the tube walls. Two accepted bridges can meet or induce transitive joins. An accepted proposal is a hypothesis, with no calibrated probability or evidence of a physical connection. Different voxel spacings may require different thresholds.

## Development choices

Six annotated 256³ cubes informed selection. On these cubes 500 of 597 proposals already shared an ID. We explored tip-distance limits from 8 to 40 voxels, centerline versus tube conflicts, tangent alignment, foreground gaps and tube radii. We selected a 24-voxel limit and a centerline check to trade off retained run length, merge counts and inferred volume. These choices used the annotations. No model is fitted and the predictor reads only the binary mask. The six scores are in-sample. Other methods had already been evaluated on all 21 public cubes before this experiment.

On the six development cubes, the filter rejected 500 same-ID proposals, 14 further proposals for length and 5 further proposals for a third ID, leaving 78. Added foreground fell from 48,803 to 20,418 voxels. Of these, 5,974 / 48,803 (12.2%) and 3,087 / 20,418 (15.1%) respectively fell within two voxels of at least one rounded annotation sample. The absolute count of nearby voxels fell. Proximity to any annotation is a coverage diagnostic and cannot tell whether two endpoints belong to the same fiber.

## ScrollGT results

The first table reports mean raw / merge-penalized expected run length in voxels at tolerance two. The final column counts cubes on which Guarded exceeds the original connected components on both scores. The second compares Repair → Guarded. Inferred voxels are sums and all other measures are unweighted per-cube means. Held out refers to the mask model's training split.

| Cohort | n | Components | Ridge v2.1 | Repair | Guarded | Both ↑ vs CC |
|---|---:|---:|---:|---:|---:|---:|
| S1 256³ primary | 5 | 163.740 / 43.794 | 144.236 / 101.198 | 166.092 / 51.066 | 165.808 / 51.638 | 5 |
| S5 256³ cross scroll | 3 | 162.033 / 48.863 | 138.500 / 108.877 | 163.183 / 54.680 | 162.557 / 54.673 | 3 |
| S5 256³ held out | 2 | 47.330 / 4.245 | 28.070 / 13.235 | 45.715 / 6.625 | 45.325 / 6.925 | 0 |
| S5 512³ cross scroll | 3 | 232.737 / 12.140 | 183.567 / 102.870 | 237.673 / 13.753 | 234.043 / 14.273 | 3 |
| S3 512³ held out | 8 | 198.642 / 15.390 | 121.730 / 68.784 | 202.324 / 19.028 | 198.444 / 19.379 | 4 |

| Cohort | Inferred voxels | Merge events | Splits | Precision | Coverage |
|---|---:|---:|---:|---:|---:|
| S1 256³ primary | 40,077 → 16,684 | 67.60 → 67.40 | 194.80 → 196.00 | 0.2685 → 0.2695 | 0.8369 → 0.8365 |
| S5 256³ cross scroll | 25,180 → 10,613 | 65.67 → 65.67 | 167.67 → 170.33 | 0.2719 → 0.2729 | 0.8681 → 0.8671 |
| S5 256³ held out | 74,772 → 33,901 | 209.50 → 209.00 | 642.00 → 644.00 | 0.1562 → 0.1580 | 0.5878 → 0.5870 |
| S5 512³ cross scroll | 356,358 → 119,129 | 491.67 → 492.67 | 2460.33 → 2494.67 | 0.2553 → 0.2565 | 0.8446 → 0.8425 |
| S3 512³ held out | 2,105,891 → 746,034 | 687.00 → 689.00 | 2823.38 → 2863.50 | 0.2437 → 0.2462 | 0.8304 → 0.8283 |

## Reproduce

Use the [pinned environment and ScrollGT checkout](REPRODUCE.md). From the repository root, set `GT` to its absolute path. The predictor needs only NumPy, SciPy and the code in `portable/`. Give the CLI a fresh output directory. It writes provisional `labels.npy`, `added.npz` recording inferred foreground, and `decisions.csv` for auditing.

```sh
(cd portable && python -B -m unittest test_guarded -q)
cube=s1_00497_02497_02997_256
target="$GT/data/fibers_$cube"
work=$(mktemp -d)
python portable/guarded.py "$target/mask.npz" "$work/guarded"
scrollgt score-fibers "$work/guarded/labels.npy" "$target" --json-out "$work/card.json"
```

The following commands validate the checked-in cards and regenerate the tables, then rerun one prediction and verify its label digest, packed flags, decision file, decision counts and complete upstream scorecard. Omit the cube argument in the second command for all 21 sequentially. Temporary volumes are removed after each score. The optional final two commands regenerate the six-cube [development diagnostic](scores/guarded-dev.csv).

```sh
python check_guarded.py
python check_guarded.py --gt "$GT" "$cube"
PYTHONPATH="$PWD:$GT/src" python portable/guarded_dev.py "$GT/data" > "$work/dev.csv"
diff -u scores/guarded-dev.csv "$work/dev.csv"
```

[Individual scorecards](scores/guarded/) · [Hashes, decisions and timings](scores/guarded.json)

The timing field `seconds` measures predictor startup through output writes on shared CPU hardware. The separate `scoring_seconds` covers the pinned CLI. The `peak_rss_kib` field is peak resident memory for the prediction subprocess on Linux. Timings are descriptive. These are local runs of the upstream scorer. Independent verification remains a separate step.
