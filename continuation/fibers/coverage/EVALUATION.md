# Which target cells failed the extension benchmark?

Use these labels **only after** the fiber coverage measurements are fixed. They require the withheld surface. No reference, error map or score is needed to measure fiber coverage on a proposed patch.

The input is the full set of 28 edge extensions in the [PHerc. 139 comparison](../../BENCHMARK.md). Each output is a square NumPy boolean array on the requested target grid. Rows and columns preserve the original order of the target mask `S`. The approved strip and surrounding padding are excluded.

For each target node we call the pinned, unmodified [upstream triangle evaluator](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/surfnet/eval/score_gpu.py) on CPU, using the approved and requested cells together for the search. As in [the earlier comparison](../../score80.py), the chunk size is 200 and only the unused reverse-distance diagnostic is subsampled. A node receives `True` if the evaluator finds no coverage, including a lateral miss greater than three scan voxels, or if the absolute error along the target normal reaches half of the winding spacing. The result is geometric disagreement with a public surface. It does not establish physical sheet identity.

**Interpret the alignment carefully.** At a given target index the evaluator searches for a nearby triangle on the predicted surface. Its vertices can have other grid indices. Pairing this label with fiber support at the corresponding proposed grid index gives an indexwise comparison. Tangential drift can separate those physical locations, and a missing prediction at one index does not guarantee that the evaluator will declare the target uncovered.

## Rebuild

First generate the original cases and CT predictions using the [reproduction guide](../../RUN.md). From this directory, with the same pinned environment and a fresh output path, run

```sh
python test_wrong_cells.py
python wrong_cells.py "$UP" "$CASES" "$PRED" "$WORK/wrong" --jobs 2
cmp wrong_cells.csv "$WORK/wrong/wrong_cells.csv"
```

For each case the script checks the upstream code, reference grid and mask hashes, metadata, approved coordinates, aggregate score, rounded wrong percentage and failure status against [the paired results](../../pairs.csv). It writes one `<case>.npy` per target. The [audit table](wrong_cells.csv) includes exact counts and SHA-256 hashes of the boolean masks in C order. The uncovered count is part of the wrong-or-uncovered count. The upstream summary rounds the wrong fraction to four decimals before converting to a percentage. Use the integer counts for pooled comparisons.

These are repeated trials on public surfaces, with several overlapping regions. Adjacent samples are correlated. Credit Mihajlo Nestorović for the evaluator and the Vesuvius Challenge for the source data. See [data attribution](../../BENCHMARK.md#attribution).
