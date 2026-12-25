# Three-axis detection and short review windows on Scroll 5

Can additional detection directions help after selecting shorter sections of each path? At equal budgets on the two 256³ held-out Scroll 5 cubes, the native scan gave **15 strict matches in 85 suggestions**. The three-axis scan gave **20 in 85**, and the union of both candidate pools also gave 20. The three-axis improvement was 9 → 12 of 41 on the first cube and 6 → 8 of 44 on the second. All 20 successes corresponded to different reference fibers within their respective cubes. The scan variants tied on the first ten per cube.

[Try both detectors on a new registered crop](review/LOCAL_WINDOWS.md) · [Per-cube data](scores/axis_windows.csv)

## Fixed comparison

A pair in the first two columns is the number of strict / wider matches. Both endpoints and at least 90% of sampled positions must agree with one uniquely nearest annotated fiber, using radii two and four voxels respectively. The equal budget is the native supply of 41 and 44 distinct labels. The final column reports strict matches over the actual suggestions available at a cap of 50 per cube.

| Candidate generation | First ten per cube, n = 20 | Equal budget, n = 85 | Total span at equal budget | Span of strict hits at equal budget | Up to 50 per cube |
|---|---:|---:|---:|---:|---:|
| Native whole | 4 / 9 | 7 / 22 | 6,392 | 449 | 7/85 |
| Three-axis whole | 5 / 10 | 10 / 32 | 6,308 | 611 | 11/99 |
| Union whole | 5 / 11 | 11 / 29 | 6,108 | 690 | 12/100 |
| Native scan | 7 / 13 | 15 / 34 | 4,439 | 791 | 15/85 |
| Three-axis scan | 7 / 11 | 20 / 48 | 4,449 | 1,047 | 21/99 |
| Union scan | 7 / 11 | 20 / 46 | 4,442 | 1,049 | 20/100 |

Span is straight-line distance between original integer endpoints in voxels. Summed spans can overlap. Totals describe the scanned suggestions, with no inference about unique length or physical connections. At the matched budget, detector changes add five strict hits beyond the native scan at almost the same total span. On the first ten per cube, the native scan has two more wider matches than either alternative. At cap 50, both the pool and number reviewed change.

## How to interpret it

The [axis diagnostic](AXES.md) supplies the two detectors. We keep the original v2.2 profile model, recentering, CT and [window rules](review/WINDOWS.md). Whole rows use complete eligible paths. Scan rows keep whole candidates in competition with contiguous crops of at least 50 voxels. Within each detector the queue allows one path per predicted ID. The selected local paths are hypotheses for review.

The union is a diagnostic. Retain native paths and add three-axis candidates, removing exact coordinate duplicates including reverse order. Each added source tree is assigned its most frequent native predicted ID over samples of the whole tree, breaking ties toward the smaller ID. All crops from it share that assignment. A majority can obscure a label switch and different windows can overlap. We have no validation of the union as a joint segmentation.

These are two already examined public cubes selected for their weak original results. Held out refers to the upstream mask model. The detector and window rules were combined without fitting or retuning. The comparison is exploratory. It does not establish a general benefit on other cubes or an effect on actual reading.

## Reproduce

Use the [pinned environment](REPRODUCE.md) and two [registered TIFFs](CT_DATA.md). From the repository root, set `GT` and `CT` to the upstream checkout and local image cache.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
work=$(mktemp -d)
python axis_windows.py "$GT" "$CT" "$work/axis_windows.csv"
diff -u scores/axis_windows.csv "$work/axis_windows.csv"
```

The script verifies the native full exports, reproduces the six queues before loading the reference skeleton, then checks whole-path results against the axis diagnostic and the native scan against the original window comparison. It emits all budgets on both cubes. Counts of supported reference identities are local to each cube.

## Does the extra axis help on the larger Scroll 5 cubes?

We followed up on all three public 512³ Scroll 5 cubes with the same local three-axis command, weights and thresholds. At 50 per cube the original whole-path, native short-window and three-axis short-window queues gave **13, 27 and 24 strict matches of 150**. At ten per cube they gave 4, 3 and 3 of 30. The wider four-voxel counts at 50 were 105, 119 and 119. The smaller-cube advantage from the third axis did not repeat here. We retain the native detector by default.

[Three-axis counts and exported NML digests](scores/axis_large.csv) · [Original comparison](review/WINDOWS.md)

```sh
python review/check_large_windows.py "$GT" "$CT" "$work/large.csv"
cmp scores/axis_large.csv "$work/large.csv"
```

This separate follow-up checks the local three-axis predictions against annotations after export. It omits the diagnostic union. The 512³ detector uses more memory and disk than the two-cube check. Run one cube at a time as in the script.
