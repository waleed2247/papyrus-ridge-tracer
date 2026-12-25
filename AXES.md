# Do three detection axes recover more reviewable paths?

On the two public 256³ Scroll 5 cubes held out by the reference mask model, Ridge chose Z and X. A diagnostic that also considered Y increased the number of distinct strictly supported reference fibers from **seven to eleven**. Pooling both sets gave **twelve**. The first ten suggestions per cube captured four strict matches with Ridge and five with either alternative. A larger candidate pool did not translate into a comparably large change at the front of the queue.

With equal per-cube prefixes totaling 85 suggestions, the respective strict / wide counts were 7 / 22, 10 / 32 and 11 / 29. These are secondary results prompted by unequal full-queue sizes.

The all-axis detector generated 24 Y-dominant paths across these two cubes, up from ten. At the strict radius only two of those 24 passed, up from one. At the wider radius twelve passed, up from three. Some of the gains involved other orientations because changing the axis competition also changes labeling, ambiguity and subsequent path extraction. On one Scroll 5 development cube the three-axis top ten dropped from three strict matches to one.

[Group and per-cube results](AXIS_RESULTS.md) · [Full counts](axis_results.csv) · [Direction check](axis_counts.csv)

## Design

This was a post hoc check prompted by the limited candidate supply on two known difficult cubes. It included all ten 256³ public cubes. The six development cubes were processed first. Both variants were specified in advance of these reruns and are reported together. We did not refit, change review thresholds, or choose a method based on the other four cubes. No 512³ cases were tested. These outputs are research diagnostics only.

- **Ridge** uses the released v2.1 predictor. It detects Z and whichever of X or Y has more transverse density peaks, favoring Y on ties.
- **Three axes** uses the identical Gaussian density and peak thresholds. For each of Z, Y and X, retain a peak only if its best directional support strictly exceeds both other families at that point. Use the existing chain construction, labeling, uncertainty marking and NML export unchanged. The diagnostic replaces the detector within each worker and restores it after each run.
- **Union** retains every native candidate. Append three-axis candidates unless their entire sequence of integer coordinates is already present in either direction. Assign the added path to the most frequent native predicted label along its samples, choosing the smaller ID on ties. Sampling uses the standard step of at most one voxel. The union serves only to measure additional candidate supply. A majority ID does not certify the path as belonging to one native label. Similar but nonidentical paths can still overlap, so distinct supported fibers matter more than the raw number of matching paths.

Each export is checked with the ScrollGT parser. All paths must span at least 50 voxels. Run the shipped mask-plus-CT scoring model, keep the first path per predicted label, and evaluate the unchanged combined fractional center adjustment. All queues are formed before loading reference skeletons. For native Ridge we verify full NML hashes, the published CT ordering and strict and wide counts across all candidates, the first ten and up to fifty. The two equal-prefix counts are an additional check prompted by the unequal supply at fifty.

## Reading the measures

- A strict match requires both endpoints and at least 90% of sampled positions to share one unique nearest reference fiber within two voxels. The wide criterion uses four. The published sampling and ambiguity checks apply to both.
- A candidate is Y-dominant when its largest absolute endpoint displacement is along Y, using the original integer path and ZYX as the tie order. Heading differs from the detection axis. The compact-component rule can retain a path even if its dominant direction was absent from detection.
- The direction check counts in-bounds reference node boxes with diagonal length at least 50, grouped by longest side. This is descriptive context. A box can span 50 without containing a usable 50-voxel segment. These counts are not a recall denominator.
- For each criterion a graph connects each predicted label to the reference identities matched by any of its candidate paths. Maximum bipartite matching counts the distinct one-to-one pairs that could be obtained with perfect selection and unlimited review. It uses annotations only after ranking. Its increase provides no guarantee of gains at a fixed budget.

## Reproduce

From the repository root use the [pinned environment and ScrollGT checkout](REPRODUCE.md) and the ten CT cubes from [the data guide](CT_DATA.md). Set `GT` and `CT` to the checkout and local CT directory. A single process is the default. Use `--jobs 2` for two workers. Each worker uses one temporary directory, retaining only counts and queue indices after each cube.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
python axis_diagnostic.py "$GT" "$CT" direction-runs --jobs 2
python axis_report.py direction-runs --csv rebuilt.csv > rebuilt.md
python axis_counts.py "$GT" > directions.csv
cmp rebuilt.csv axis_results.csv
cmp rebuilt.md AXIS_RESULTS.md
cmp directions.csv axis_counts.csv
```
