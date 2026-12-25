# Two proposed bridges in the source CT

![Two oblique views. Fiber 442 follows the added region in Scroll 3. The Scroll 1 proposal runs between fibers 66 and 59.](compare_ct.png)

Teal shows the original binary foreground used by connected components. Gold shows only newly inferred voxels. The last column adds selected hand-traced ScrollGT centerlines. In the upper example fiber 442 follows the central proposal. In the lower example the proposal runs between two distinct annotated trajectories. This is a reason to inspect it before using it as a geometric constraint.

## A check in three dimensions

The script rounds the center of each field to a voxel, verifies that Repair added it and computes the minimum Euclidean distance across **all** line segments of the original skeleton, including fibers omitted from the display.

| Cube | Local voxel (Z, Y, X) | Nearest fiber ID | Distance in voxels |
|---|---|---|---|
| `s3_00994_01994_00494_512` | 83, 352, 63 | 442 | 1.985 |
| `s1_00497_02497_02997_256` | 192, 39, 59 | 59 | 7.819 |

These are point measurements. ScrollGT computes its benchmark scores separately. We selected these examples after inspecting predictions against annotations, looking for elongated additions with agreement or disagreement near the gap. The Scroll 1 cube was used during development. Neither example estimates the frequency of errors or establishes the physical identity of a fiber. Repair uses the binary mask alone at inference.

## How to read the projections

Each row covers 54 × 34 voxels at 7.91 µm per voxel. The bar spans 10 voxels (79.1 µm). All panels in one row use the same oblique plane, with the horizontal direction along the principal axis of a connected region of added voxels. The script records the center and direction in local ZYX coordinates.

- Each panel samples nine parallel planes at unit spacing from −4 through +4 voxels along the normal. The first column shows the mean of trilinearly interpolated 8-bit CT samples, windowed between its 1st and 99th percentiles. Overlay panels dim that same image.
- Both binary masks use trilinear interpolation for display. Opacity increases with the square root of summed occupancy. Teal reaches 85% opacity at nine occupied samples and gold reaches 95% at four. Gold is drawn last. The two masks are disjoint in 3D but can cover the same pixel in projection.
- The reference lines are projected straight edges between annotation nodes, clipped to the slab. A line can end at a slab boundary. Nearby lines and foreground can be at different depths. Inspect the full volume before accepting a bridge.

## Reproduce from the repository root

Use the pinned ScrollGT checkout and predictor environment in [REPRODUCE.md](REPRODUCE.md). The figure additionally requires Pillow (tested with 13.0.0) and DejaVu Sans regular and bold. Use a fresh output directory. The CT download includes just these two public cubes.

```sh
python -m pip install Pillow==13.0.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
a=s3_00994_01994_00494_512
b=s1_00497_02497_02997_256
python fetch_ct.py "$a" "$b" --out ct
for cube in "$a" "$b"
do
    python portable/repair.py "$GT/data/fibers_$cube/mask.npz" "runs/$cube"
done
python compare_ct.py --gt "$GT" --ct ct --runs runs --out rerender.png
```

The renderer verifies CT, skeleton, input mask and packed additions against the two manifests. It prints the 3D distances above. Font rendering may vary across systems.

*CT imagery from EduceLab-Scrolls, © EduceLab/The University of Kentucky. Cropped, resliced, projected and annotated for this comparison. [Full attribution and CC BY-NC 4.0 terms](CT_DATA.md).*
