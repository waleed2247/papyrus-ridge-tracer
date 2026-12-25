# When fiber guidance helps and when it hurts

![Two Scroll 5 CT sections comparing CT alone, a straight prior and a refined fiber cue. Both priors avoid a jump in the upper trial. Only the refined cue jumps in the lower trial.](strip_figure.png)

Teal marks the starting reference surface. Pink marks its nearest competing mesh along the sampled rays. Gold shows the strip fit. Every panel in a row uses the same start, frame, CT and contrast window.

- **Seed 1843, rank 7.** CT alone follows the competing mesh closely enough to trigger a 44-position run. Both the straight prior and the refined fiber cue avoid the jump. The straight prior has slightly lower mean absolute depth error.
- **Seed 1320, rank 37.** The refined cue introduces a 24-position run. CT alone and the straight prior avoid the jump. The red bar ends before the path does because the fit moves more than seven voxels from a competing surface. It has not returned to the starting mesh.

Both trials run forward (+1) in `s5_07994_01994_05494_512`. These are deliberately selected extremes. Among eligible directions of CT-ranked seeds 1–50 in the two Scroll 5 cubes below, we compared the jump flags for CT alone and the refined cue. Within each direction of change, we selected the longest wrong-sheet run in the jumping method, breaking ties by rank, cube ID, seed number and then forward direction. The straight control had no role in selection. The examples illustrate the test and cannot establish a typical effect or verified physical sheet identity.

## Reading the sections

For each row the display samples one center plane with trilinear interpolation, clipping to the in-frame 1st and 99th intensity percentiles. Both axes use eight pixels per voxel. The fitting algorithm uses the full nine-voxel transverse width. The straight prior favors zero relative depth where the original cue is active. It leaves the CT fit free to curve.

The script checks the 49 reference intersections against the saved mesh and validates each displayed path and its sampled intensities. Mean error is mean absolute depth error against the starting mesh across the 49 positions. Red marks an assessable position where any competing mesh is at least two voxels closer to the fit than the starting mesh and at most seven voxels from the fit. A jump requires at least eight consecutive marked positions. All 49 positions are assessable in both examples. The pink line shows the closest competitor to the starting mesh. The metric tests all competitors.

## Replay from the repository root

Use Python 3.12, the pinned numerical environment, Pillow 13.0.0 and DejaVu Sans regular and bold. Set `GT` to the pinned ScrollGT checkout. Use fresh outputs. The first three commands generate the study inputs and saved strip trials. If those already exist, run only the figure command with their paths.

```sh
a=s5_06994_00994_04994_512
b=s5_07994_01994_05494_512
python fetch_ct.py --out ../ct "$a" "$b"
python fetch_sheets.py --cache ../s5-mesh --out ../triangles "$a" "$b"
PYTHONPATH="$GT/src" python strips/experiment.py "$GT" ../ct ../triangles ../strip-runs "$a" "$b" --save-strips
python strips/strip_figure.py --runs ../strip-runs --mesh ../triangles --ct ../ct --out ../strip_figure.png
```

[Source data and citation](../CT_DATA.md) · G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri* and the Scroll 5 segment contributors. This figure crops, reslices, windows and annotates public CT and mesh data. It is provided under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
