# When a surface tracks another winding

These are the two largest **post hoc** changes in hit rate between Ridge offsets and the initial tangent in the [97 Scroll 5 trials](PATCHES.md). Across the [full study](PATCH_RESULTS.md), the initial tangent had the lowest pooled hit rate at 38.380%. Ridge offsets gave 39.188% and CT alone gave 42.290%. The examples show how a surface can look fibrous even where it leaves the reference winding.

## W081 · 15.08 percentage points fewer hits

![Matching surface reslices and XY sections for winding 81. The initial tangent fit dips far below the reference. Ridge offsets bring part of the fit back to the reference.](patch_gain.png)

In the right half of the section, the tangent-guided fit dives past a competing surface. The Ridge-guided fit briefly rejoins the teal reference. Its hit rate falls from 57.63% to 42.55% across 29,829 assessable sites. A break in the red bar can also mean that the fit moved too far from **every** known winding to count as a hit. The whole-patch mean absolute error guards against this blind spot.

## W052 · 19.26 percentage points more hits

![Matching surface reslices and XY sections for winding 52. Near the edges, the Ridge fit follows the upper competing winding while the initial tangent stays closer to the reference.](patch_loss.png)

Here the Ridge-guided fit approaches the pink winding on both sides of the section. Across 37,400 assessable sites it improves on CT alone (42.90% to 36.87%), but the initial tangent is considerably better (17.61%).

## Reading the panels

Each top image samples the original CT along a different fitted surface, interpolating in Y at integer X and Z. All three start on the same 24 rows above the white line. The initial tangent and Ridge methods place guidance at the same positions. One extrapolates the starting slope and the other uses the relative Y displacement of the traced fiber. The CT fit can bend in both cases.

The gold dashes locate the XY section shown below. Teal marks the reference and gold the fit. Pink follows the nearest other winding in Y **to the reference**. We break the pink line at gaps or jumps greater than three voxels. The score checks every competing winding. A site beyond the start is assessable if the nearest competitor lies 10–36 voxels from the reference. Red marks a hit where a competitor is within seven voxels of the fit and at least two closer than the reference. Blue-gray marks other assessable sites and pale gray marks excluded sites. The mean absolute Y error uses all 44,800 positions beyond the start.

The displayed slices maximize the net change in hit count in the same direction as the selected trial. These public mesh references have incomplete coverage and uncertain physical sheet identity. Neither the score nor visible striations certify correct unwrapping.

| Cube | Winding | Local start (Z, X) | Propagation | Global section Z |
|---|---|---|---|---:|
| `s5_06994_00994_04994_512` | w081 | 256, 32 | +Z | 7446 |
| `s5_07994_01994_05494_512` | w052 | 256, 256 | +Z | 8362 |

## Reproduce the figures

Use the [study environment](PATCHES.md), Pillow 13.0.0 and DejaVu Sans regular and bold. From the repository root, set `GT` to the pinned ScrollGT checkout. Use fresh output directories. With all 97 saved maps and verified CT already available, run just the last command.

```sh
a=s5_06994_00994_04994_512
b=s5_07994_01994_05494_512
python fetch_ct.py --out ../ct "$a" "$b"
python fetch_sheets.py --cache ../s5-mesh --out ../triangles "$a" "$b"
PYTHONPATH="$GT/src" python strips/patch_study.py "$GT" ../ct ../triangles ../patch-runs --save-maps --jobs 1
python strips/patch_figure.py --runs ../patch-runs --ct ../ct --out ../patch-figures
```

The renderer checks the frame, common seed, assessable mask and the sampled intensities against the source CT for the two selected trials. Each row uses a shared 1st–99th percentile contrast window across all three methods. Both axes use 1.5 display pixels per voxel.

[Source credits](../CT_DATA.md) · G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*, [Scroll 5 segment contributors](../S5_SHEETS.md), the fiber model authors and ScrollGT contributors. The two figures crop, reslice, window and annotate these data. They are provided under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
