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

## Ask an unwrapper which continuation they would keep

From this directory use the same inputs to produce a smaller card. No score map is needed. This command adds no reference continuation, method name or score to either pair. The checked strip is shared by all fits. The reference is used to center the crop as above. The original XY planes are unchanged.

```sh
python review_card.py "$W" "$PRED" "$W/split-ct" "$W/PHerc139-review-card.png"
```

Suggested prompt for each row — follow the white line to the dot. Which cyan continuation would you keep, A, B, both, neither or unsure? What would you check next? Keep uncertain answers. The two examples were selected for discussion and a single slice can be misleading. This is informal feedback. The public comparison already gives away the methods.

<details>
<summary>Reveal the order after reviewing the card</summary>

The pair compares the M7-smoothed GrowPatch fit with the same fit after the local edit. In row 1 (w056) A is smooth and B is the repair. In row 2 (w058) A is the repair and B is smooth. The letters identify columns only. No option is a verified answer.

</details>

To evaluate practical use, try an [operator run](OPERATOR.md) on an eligible new patch. Report whether the output opened, which regions you kept or rejected and where it introduced an extra correction. A runnable input description and the first error message are useful even if the tool did not run. Omit private paths, credentials and restricted data.

## Inspect the neighboring planes

With the same cache, compute matched native XY sections at the central plane and at ±6 slices. Run from this directory with the work and prediction paths above.

```sh
python slices.py "$W" "$PRED" "$W/split-ct" "$W/PHerc139-neighboring-slices.png"
```

The columns correspond to the two rows of the discussion card. The orange contour is A and the blue dots are B throughout. The underlying algorithms switch letters between cases. The six planes are spaced by 56.172 µm within each case. The contours are intersections with each specific CT plane. The left panel in each pair shows the scan alone. The reference continuation is hidden.

For review, record three decisions separately.

* Does the path appear to move onto a neighboring sheet?
* Might it be following a different layer within one sheet, or crossing between those layers?
* Would you keep the path for flattening, edit it, or leave it unresolved?

Uncertainty is a valid answer to either interpretation. A numerical miss against one mesh can occur in all of these situations. Neither a split between layers nor a change in the number of threshold errors independently establishes a sheet jump. Examine more planes or a longer stretch whenever the visible context is insufficient. Keep the original scores intact and record operator judgments separately.
