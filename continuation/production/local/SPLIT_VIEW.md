# Recreate the native CT comparison

Run from this folder after the PHerc. 139 five-case replay and the local repair test. W points to the original GrowPatch replay workspace, PRED to the directory of repaired NPZ files and SCORES to the directory with masks.npz from score.py. Use an empty destination filename.

```sh
python split_view.py "$W" "$PRED" "$SCORES/masks.npz" "$W/split-ct" "$W/PHerc139-local-repairs.png"
```

Use NumPy, Pillow and the DejaVu Sans regular and bold fonts. Pass `--font-dir PATH` if needed. Add `--offline` to reuse the verified cache. The first run downloads the array metadata and ten [pinned](split-ct.json) 128³ native CT blocks (20 MiB). The renderer checks all eight mesh digests and the six local counts. No image or mesh is included here.

The two previously reported [wide CT splits](../transfer/divergence/EARLY139.md) with local GrowPatch errors lie at active grid row 160, column 45 on A and row 192, column 45 on E. The images show a single original XY plane at the rounded z of the reference vertex, z = 6795 on A and z = 5922 on E. Each square spans 165 × 165 native voxels at 9.362 µm pitch (1.545 mm across). X increases rightward and Y downward. The continuous grayscale window maps intensity 30 to 15 and 160 to 255 with clipping at either end.

The white line follows the checked band to its final column. A circle marks the intersection of that column with the plane. Amber and cyan are intersections of actual surface triangles with the same plane. The diagonal joins the upper-left and lower-right corners in grid coordinates. Where contours coincide, cyan can cover amber. The leftmost column shows the same section without overlays.

The counts are separate 3D diagnostics using all 121 reference positions in the 11 × 11 neighborhood, including uncovered positions. This fixed view shows both edited locations. Neither the slice nor the threshold test establishes physical sheet identity. A still deviates sharply near the join and E's zero count applies only to this neighborhood.

Giorgio Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite), ESRF scan 20250728140407 of PHerc. 139. Derived CT crops and overlays under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). [Upstream methods and data credits](../README.md#credits).
