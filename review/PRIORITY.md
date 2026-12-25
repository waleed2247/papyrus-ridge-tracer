# Which fiber paths should an annotator open first?

On eight public Scroll 3 cubes the original geometry queue gave 33 strict matches in 80 suggestions. Training a ranker on local mask measurements increased the count to 43. Including scan intensities raised it to **52 of 80**, with a gain over geometry on every cube. A separate refinement of the same selected paths brought the count to 58. On two held-out Scroll 5 cubes the corresponding counts were 3, 2, 3 and 4 out of 20. The result depends strongly on the scroll.

## Make a review queue

Run commands from the repository root using the [pinned environment](../REPRODUCE.md). Set `GT` to the ScrollGT checkout. This example needs the public mask, metadata and corresponding CT. The generator does not load reference skeletons.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cube=s3_00994_00494_01994_512
python fetch_ct.py --out ../ct "$cube"
PYTHONPATH="$GT/src" python review/priority.py "$GT" ../ct "$cube" ../ten
```

The output has three files.

- `choices.json` lists seed numbers, predicted label IDs, endpoint spans and ranking scores. These scores are for ordering only.
- `queue.nml` contains the unmodified integer trees in rank order with their original IDs. The pinned export uses the placeholder dataset `local-frame-check`. Use the local command below to work with a named dataset.
- `centers.json` contains proposed fractional coordinates in cube-local ZYX for those same seeds. The NML digest identifies the complete source export before selection. Use [the frame guide](CENTERS.md) for registration. Every node rounds to its original voxel.

Add `--count 50` for a larger queue. With the [pinned Villa parser](CENTERS.md#optional-vc3d-v4-files) on `PYTHONPATH`, add `--vc3d` to write unbound v4 transfer files in full-scroll XYZ. The transfer uses the fractional positions. Check alignment in the original volume before using any path. None of these files certify a winding, sheet assignment or physical connection.

## Use a new cube

The local command needs an aligned packed binary mask and C-order ZYX CT array. Both must describe the same isotropic 7.91 µm cube at the same full-resolution origin. Use [the Zarr importer](../ZARR.md) to extract the pair if necessary. The CT must be uint8 in the benchmark intensity convention or uint16, which is divided by 257 with integer truncation. The model was evaluated on 256³ and 512³ cubes. It may fail on different masks, acquisition settings or scrolls.

```sh
# Example for a cube at full-scroll ZYX (13497, 1497, 2497) on Scroll 5.
# Replace the name and dataset to match your own registered source.
PYTHONPATH="$GT/src" python review/local_priority.py mask.npz ct.npy ../my-queue \
  --name s5_13497_01497_02497_256 --dataset "$FULL_SCROLL_DATASET" \
  --voxel-um 7.91 --confirm-aligned
```

The name encodes `sN_Z_Y_X_SIDE` in **voxels**, always in ZYX order. It supplies the absolute offset used in the NML. Verify this information independently. The local command checks dimensions and path integrity but cannot detect a wrong or mirrored scan of identical shape. It also writes `full.nml` and `frame.json` with input digests. Keep generated files private as required by the source terms.

## What was compared?

Candidates are [Ridge v2.1 paths](NML.md) with endpoint separation of at least 50 voxels. Take the first path for each distinct predicted ID. Compare the first ten and up to fifty per cube. Each count below is **strict / wider**. Both endpoints and at least 90% of the path samples must have the same unique nearest hand-traced fiber within two or four voxels, respectively. The [evaluation](evaluate.py) samples edges at most one voxel apart and rejects ties between different fibers. A pass describes spatial agreement. A failure can also reflect incomplete annotations.

| Public group | Reviewed | Geometry | Learned mask | Mask + CT | Same CT choices, refined |
|---|---:|---:|---:|---:|---:|
| Development, six cubes | 60 | 9 / 41 | 9 / 46 | 10 / 47 | 11 / 47 |
| Scroll 1 follow-up 256³ | 20 | 1 / 10 | 1 / 12 | 0 / 13 | 0 / 12 |
| Scroll 3 held-out 512³ | 80 | 33 / 66 | 43 / 71 | **52 / 74** | **58 / 74** |
| Scroll 5 cross-scroll 512³ | 30 | 2 / 21 | 4 / 23 | 3 / 20 | 4 / 20 |
| Scroll 5 held-out 256³ | 20 | 3 / 8 | 2 / 8 | 3 / 9 | 4 / 9 |

| Larger budget | Reviewed | Geometry | Learned mask | Mask + CT | Same CT choices, refined |
|---|---:|---:|---:|---:|---:|
| Development, six cubes | 300 | 15 / 150 | 19 / 160 | 20 / 168 | 25 / 175 |
| Scroll 1 follow-up 256³ | 100 | 3 / 45 | 3 / 50 | 2 / 47 | 4 / 48 |
| Scroll 3 held-out 512³ | 400 | 141 / 312 | 173 / 337 | **195 / 330** | **203 / 332** |
| Scroll 5 cross-scroll 512³ | 150 | 6 / 93 | 9 / 94 | 11 / 102 | 13 / 105 |
| Scroll 5 held-out 256³ | 85 | 6 / 23 | 6 / 22 | 6 / 22 | 7 / 22 |

On Scroll 3 the CT ranker improved strict counts over geometry on all eight cubes at both budgets. The first ten CT choices averaged 88.5 voxels of span, against 77.8 for geometry and 85.6 for the learned mask. Using [unselected predictions matched on span](GEOMETRY.md#selection) as a second control, the 80 matched CT selections gave 52 strict matches against 12 alternatives, and 74 wider matches against 38. The alternative matching is repeated separately for each ranker. At fifty suggestions, mask alone did better on the wider measure than the CT ranker. On the Scroll 1 follow-up cubes even the refined top tens failed every strict test.

## Training, controls and exposure

Both learned models used 876 eligible paths on the six public development cubes specified in [the original manifest](../manifest.json), three from Scroll 1 and three from Scroll 5. The target is the mean of the two binary match indicators. Each path contributes equally. Geometry uses the original [thickness and direction rule](GEOMETRY.md). The learned mask alternative uses the same feature extraction and fitting procedure as the CT model, omitting the 68 intensity features.

For each path sample 25 positions at equal arc-length intervals including endpoints. Use a tangent estimated over ±5 voxels. In the transverse plane sample 12 rays each at radii 1.5, 3, 5 and 8, with trilinear interpolation and nearest boundary extension. Scale CT using its 5th and 95th percentiles on a stride-four cube sample. At each position measure the center, four ring means, four center-minus-ring contrasts, four opposite-ray asymmetries and four angular standard deviations. Summarize these fields with means, standard deviations, mean absolute successive differences and endpoint means. Add six path-shape quantities including span, tortuosity and bend. No absolute position or cube ID enters the classifier.

Fit a standardized linear logistic model with an unpenalized intercept and L2 term 300 × squared weight norm / 2 on the summed loss. Exploratory leave-one-development-cube-out comparisons used penalties 30, 100 and 300. The models and evaluation were fixed locally before the 15 follow-up results. The final column combines ranking and [independently developed subvoxel adjustment](CENTERS.md) after seeing their separate results. It is a secondary analysis. Public benchmark results were already known, including the original geometry results. Held-out refers to the upstream mask model. Paths within a cube are dependent. There was no blinded human trial or hidden benchmark. These review metrics do not change ERL.

[Data sources and licenses](../CT_DATA.md) · [Weights](profiles.json) · [All orders and counts](../scores/profiles.json) · [Paired refinement results](../scores/priority.json)

## Reproduce

Use the pinned environment, a fresh output file and the commands below. The training and evaluation commands require the reference skeletons. A fresh prediction for every cube can take several minutes on CPU. For cached, digest-checked input use `--nml-dir` with `priority.py` or `check_priority.py` as in [the subvoxel guide](CENTERS.md).

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python fetch_ct.py --out ../ct --all
PYTHONPATH="$GT/src" python review/fit_profiles.py "$GT" ../ct ../refit.json
cmp ../refit.json review/profiles.json
PYTHONPATH="$GT/src" python review/evaluate_profiles.py "$GT" ../ct all
PYTHONPATH="$GT/src" python review/check_priority.py "$GT" ../ct all
```

Training reproduced byte for byte locally. Library and hardware changes may affect floating-point fitting. For the published order checks, use the shipped coefficients.
