# Thin contacts and short gaps

Two neighboring strands can touch at a single voxel in a segmentation. One strand can also break into two pieces where contrast drops. This method handles both situations. It splits thin contacts and proposes short, directionally supported connections. The output is a revised segmentation with local instance IDs. All inferred voxels are marked in a separate array.

## Why change the foreground?

With fixed support and a fixed nearest-voxel tolerance, the single-ID baseline gives a tight upper bound on raw expected run length (ERL). Within any covered stretch, splitting its length into nonnegative parts cannot increase the sum of their squares. Background still breaks the stretch no matter how IDs are assigned. The reference 26-neighbor connected components already attain this upper bound at published precision on two of the six development cubes. On the other four, the available headroom is only 0.05, 0.12, 0.09 and 0.96 voxels. This limit applies to raw ERL alone. The single-ID baseline collapses the merge-penalized score.

A real interruption in a mask can hide a physically continuous fiber. Filling a plausible gap changes support. Always compare coverage, voxel precision, added volume, splits and merge events alongside **both** ERLs. Scores for this method cannot establish an advantage in relabeling identical foreground.

## Algorithm

1. Label 26-connected components of the input. Erode one voxel using the six face neighbors. Treat exterior space as unknown by retaining border support. Within each original component, keep 26-connected eroded cores containing at least 40 voxels. If two or more survive, assign the original component's voxels to their nearest surviving core in Euclidean distance. Otherwise leave the component alone.
2. Find ridge chains on the original mask with the bundled stable-sort tracer. Merge the labels visited consecutively along each chain. This reunites a thin section when a coherent ridge traverses it. A mistaken ridge can also reconnect a true split.
3. Estimate an outward tangent at each tip by least-squares regression of coordinates against sample index over at most 14 samples. Consider tip pairs from distinct chains within 52 voxels. Each tip must face the other and the opposing tangents must agree to less than 60 degrees.
4. Rank pairs by the mean perpendicular displacement from each extrapolation ray plus three times one minus the tangent agreement cosine, plus 0.07 times tip distance. Greedily reserve unmatched pairs from lowest cost upward. Only draw a bridge if its cost is below 8 and its length is at most 40 voxels. A better-ranked pair beyond this limit still prevents using a weaker alternative at either tip.
5. Union the labels of the accepted tip pairs. Interpolate along the straight segment with about two samples per voxel and round the samples to the nearest grid point. Around each, fill a ball of radius 2.5 voxels. Existing foreground and earlier interpolations always take precedence at a conflict. Every newly occupied voxel appears in the added mask.

## Run and inspect

From the repository root, use a fresh destination.

```sh
(cd portable && python -m unittest test_repair)
python portable/repair.py "$GT/data/fibers_s1_00497_01497_03997_256/mask.npz" repaired
scrollgt score-fibers repaired/labels.npy "$GT/data/fibers_s1_00497_01497_03997_256" --json-out card.json
```

The output is a ZYX int32 volume with background zero and a packed Boolean map. To see exactly which foreground voxels were inferred, use the bundled mask reader from the repository root.

```python
import numpy as np
from portable.ridge.trace import load_mask

labels = np.load("repaired/labels.npy", allow_pickle=False)
added = load_mask("repaired/added.npz")
original_mask = (labels > 0) & ~added
```

The added map locates new volume only. It cannot identify every proposed connection. Two existing pieces can share an ID with no new voxel between them. Dropping added voxels preserves the new ID assignments.

## Exposure and limits

Development used six public annotated 256³ cubes. Exploratory comparisons varied erosion radius and minimum core size, the length of ridge evidence needed to unite labels, gap length, cost and tube radius. The selected configuration improved both ERLs over connected components on all six in these development comparisons while keeping inferred volume below 2% of original foreground per cube. The development comparison used a fast approximation for candidate selection. Use ScrollGT scorecards for reported benchmark values. No learned parameters, source CT, reference skeleton or target coordinates are needed at inference. Earlier benchmark results from other tracers were known.

The gap geometry alone is ambiguous. A plausible interpolation can cross an unrelated strand, join separate layers, or miss a curved trajectory. The original mask can already contain incorrect joins, and contacts wider than the erosion scale can survive unchanged. Parallel and branching fibers need particular care. Verify each proposed connection in the original scan before using it to constrain a surface. The benchmark does not establish that a winding, surface or reading improved.

## Separate the effects of support and labeling

Run the diagnostic on a saved prediction and its own official scorecard. Use the pinned ScrollGT environment.

```sh
PYTHONPATH="$GT/src" python ablate.py "$GT/data/fibers_s1_00497_01497_03997_256" repaired card.json
```

The diagnostic reports a two-by-two comparison.

| Foreground | Fresh 26-connected components | IDs assigned by the repair method |
|---|---|---|
| Input mask | original_cc | original_repair_ids |
| Input plus inferred voxels | repaired_cc | repaired_ids |

The upper-right condition removes the inferred voxels *after* assigning IDs. It preserves links that the repair method inferred across gaps. The lower-left condition discards those IDs and labels the revised binary segmentation from scratch. This isolates how the output depends on reconstructed support and instance assignments. It does not determine which individual processing step caused a gain.

The diagnostic resamples every reference trajectory once with ScrollGT's own half-voxel iterator. At each rounded in-bounds grid point, it searches all 33 offsets within two voxels, sorting by squared distance then X, Y and Z to resolve ties. Skipped samples and walk boundaries break a stretch. It checks both ERLs, splits, merge events, merged IDs and coverage against the recorded component floor and official repaired prediction. A mismatch stops evaluation. Values for the two intermediate conditions are diagnostic estimates. For formal scoring use the unmodified ScrollGT CLI.
