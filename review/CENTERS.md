# Subvoxel proposals for Ridge review paths

On the eight 512³ Scroll 3 cubes held out of the mask model's training, the number of paths meeting the two-voxel annotation test rose from **1,261 to 1,534 of 9,681**. There were 406 gains and 133 losses. Every proposed control point rounds back to its original voxel. The adjusted coordinates are for inspection. The NML, instance labels and ScrollGT leaderboard scores stay unchanged.

## Try one cube

From the repository root, install the [project requirements](../requirements.txt) and set `GT` to [ScrollGT at the pinned commit](https://github.com/jonmarrs/scrollgt/tree/cd496a298e277aeabfc3ede83304f8df869ecc76). Use Python 3.12. Keep the cache and outputs outside the repository.

```sh
cube=s5_13497_01497_02497_256
python fetch_ct.py --out ../ct "$cube"
PYTHONPATH="$GT/src" python review/export_centers.py "$GT" ../ct "$cube" ../subvoxel
PYTHONPATH="$GT/src" python review/evaluate_centers.py "$GT" ../ct "$cube"
PYTHONPATH="$GT/src" python review/test_centers.py -v
```

The export checks the mask and metadata, runs Ridge, verifies its output hashes and generates the [full unedited NML](NML.md) in a temporary directory. It validates the original integer edge boxes and the full NML digest before proposing changes. No reference skeleton is needed for export. The evaluator reads the pinned annotations after computing all five versions of each eligible path.

Open `../subvoxel/centers.json` to see **UNREVIEWED** proposals. Each entry retains its tree number, original name with the source ID and ordered node IDs. The original and proposed points are zero-based **cube-local ZYX** in voxels, indexed by the same node list. Add `origin_zyx` once to obtain absolute full-scroll ZYX. Reverse once for XYZ. Each voxel is 7.91 µm. For the example, the origin is [13497, 1497, 2497] in ZYX. No resampling, binding or image data is included.

### Optional VC3D v4 files

Set `VILLA` to the [pinned Villa checkout](https://github.com/ScrollPrize/villa/tree/54e1f07ad8097953035351f4b1db834ee1d59c99). This example exports one seed. Omit `--seed 11` to include all eligible paths.

```sh
PYTHONPATH="$VILLA/vesuvius/src:$GT/src" python review/export_centers.py \
  "$GT" ../ct "$cube" ../subvoxel-v4 --vc3d --seed 11
```

The directory `../subvoxel-v4/vc3d` contains unbound transfer files. Both control and line points use absolute full-scroll XYZ with fractional coordinates. The exporter reads each saved file back with [Villa's Python parser](https://github.com/ScrollPrize/villa/blob/54e1f07ad8097953035351f4b1db834ee1d59c99/vesuvius/src/vc3d_fiber_format/__init__.py) and checks version, UUID and coordinates. Tests covered 44 paths and 732 points on the example and 1,072 paths and 24,554 points on `s3_00994_00494_01994_512`. The C++ importer and interactive use remain untested. Follow the [transfer precautions](NML.md#optional-vc3d-v4-transfer) before linking any volume.

## What changed

Eligibility uses the original endpoint span of at least 50 voxels. Every comparison uses the same paths, edges and node count. Multiple paths can share one source label.

1. Estimate the tangent between offsets of ±7 voxels along the original path. Sample 16 evenly spaced rays in the transverse plane using trilinear interpolation with nearest boundary extension.
2. At radii 1, 2, 3 and 4, compute a centroid using foreground as the weight. Compute a second centroid from positive CT excess over the median intensity at radius 6. Multiply weights by radius to account for ring area and bound each denominator below by one.
3. Add 0.75 times the mask displacement and 0.15 times the CT displacement to the original point. Fit a local line along original arc length with Gaussian bandwidth six voxels. Remove the longitudinal component of the predicted shift.
4. Limit displacement to two voxels, then clip each axis to ±0.49 voxels and stay inside the cube. This preserves the original rounded nodes and their inclusive voxel boxes. A continuous line between adjusted points can still follow a different route inside its box.

The smoothing control omits both centroid shifts. Each single-input control omits the other centroid. All three apply the same smoother and limits. The CT control still starts from mask-derived paths.

## Annotation comparison

The [review metric](evaluate.py) requires both endpoints and at least 90% of samples to lie within two voxels of the same uniquely nearest annotated fiber. Ties between fibers do not count. The primary sampler includes endpoints and spaces samples at most one voxel apart. Counts below are successful paths.

| Public group | Eligible | Original | Smooth | Mask | CT | Combined |
|---|---:|---:|---:|---:|---:|---:|
| Development S1 256³ | 458 | 12 | 13 | 17 | 16 | 19 |
| Development S5 256³ | 418 | 15 | 19 | 20 | 21 | 21 |
| Follow-up S1 256³ | 282 | 5 | 10 | 8 | 11 | 10 |
| Held-out S3 512³ | 9,681 | 1,261 | 1,377 | 1,487 | 1,442 | 1,534 |
| Cross-scroll S5 512³ | 3,894 | 67 | 84 | 95 | 84 | 96 |
| Held-out S5 256³ | 91 | 6 | 6 | 7 | 6 | 7 |

The six development cubes were used to explore several weightings and smoothing scales. We froze [the method](recenter.py) and controls locally before evaluating the other 15 cubes. This was an internal experiment on public data. The reference labels were available to the community throughout. Held-out status refers to the upstream mask model.

Across the other 15 cubes, 454 paths gained support and 146 lost it. Counts rose on 14 cubes and tied on one. The combination added 50 net successes over the mask control, with 97 gains and 47 losses. Much of the improvement comes from geometry and mask information. At radius four, the mask control outperformed the combination on Scroll 3, 5,110 versus 5,100. Support is still sparse, and paths in one cube are dependent. These counts do not establish tracing accuracy outside the benchmark, a physical fiber connection, saved review time or better surface reconstruction.

### Sensitivity to sampling

As follow-up checks, we held each original edge's interval count and interpolation fractions fixed for both paths, then separately checked only the two endpoints. Fixed fractions can give sample spacing above one voxel on lengthened edges. Both checks use radius two and the same nearest-fiber rule.

| Scroll 3, 9,681 paths | Original | Combined | Gained | Lost |
|---|---:|---:|---:|---:|
| Primary sampling | 1,261 | 1,534 | 406 | 133 |
| Fixed fractions | 1,261 | 1,531 | 406 | 136 |
| Endpoints only | 2,351 | 2,646 | 480 | 185 |
| Every primary sample required | 472 | 679 | 303 | 96 |

[Per-cube counts and paired changes](../scores/centers.json) include radii two and four. To replay all comparisons, use the following commands.

```sh
python fetch_ct.py --out ../ct --all
PYTHONPATH="$GT/src" python review/evaluate_centers.py "$GT" ../ct all
```

For repeated runs, supply `--nml-dir DIR` to the exporter or evaluator. Each requested cube must have its exact `DIR/<cube>.nml` generated by `review/to_nml.py` with default minimum length, the pinned Ridge output and `--dataset local-frame-check`. The cache accepts only [these complete-file digests](center_inputs.json). The dataset name is a reproducibility placeholder. Use an independently verified scan identity for live review.

### Credits and data terms

The inputs come from EduceLab-Scrolls for S1 and S3 and Vesuvius Challenge – CT Scans of Herculaneum Papyri for S5. See the [scan attributions, licenses and frame checks](../CT_DATA.md) before use or sharing. The code license does not cover the scans. Treat generated paths as unreviewed derivatives and preserve source credits and modification details.
