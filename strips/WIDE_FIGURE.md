# Tracking a single patch with two CT estimators

![The narrow CT fit starts on the reference and crosses a competing winding. Both wide CT fits stay much closer to the reference in the selected section.](wide_figure.png)

**Scroll 5, w052, extending along +X.** The gold fit in the narrow tracker leaves the teal reference, passes the pink competing winding and keeps going. The wide tracker estimates orientation from a larger volume using a different slope estimator. Even without fiber cues it avoids every scored competitor hit on this patch. Its mean absolute Y error is still 5.16 voxels. Adding Ridge offsets reduces this to 4.65 here.

The upper images sample the same CT volume along the three fits. The white line ends the shared 24-column start. Gold dashes locate the XY section below. Red indicates a hit on that section. The percentages above use all 33,534 assessable positions in the patch. [Reading the overlays](PATCH_FIGURE.md) explains the score, contrast windows and reference limitations.

We selected this example after scoring. Of 50 +X trials, 41 had at least one assessable position with direct Ridge support. We sorted these by the reduction in CT-only hit percentage from narrow to wide and took the median trial. Its 580 assessable cue positions determine the section by their lower median Z. The selected trial is in `s5_07994_01994_05494_512`, starting at local (Z, X) = (256, 256). It shares a patch with the [adverse +Z example](PATCH_FIGURE.md), with a different start and direction.

Zero hits on this patch is an unusually good absolute result. Across **all 97 trials** the pooled CT-only rate fell from [42.290%](PATCH_RESULTS.md) to [22.686%](WIDE_RESULTS.md). Wide CT with Ridge offsets gave 21.827%, while the initial tangent control gave 21.004%. These meshes provide a geometric proxy for sheet identity on two cubes.

## Reproduce

Use the same inputs and environment as the [patch figures](PATCH_FIGURE.md). Generate both sets of saved maps in fresh directories. Set `GT`, `CT` and `MESH` as in the [patch study](PATCHES.md).

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
python strips/patch_study.py "$GT" "$CT" "$MESH" ../patch-runs --save-maps
python strips/patch_study.py "$GT" "$CT" "$MESH" ../wide-runs --wide --save-maps
python strips/wide_figure.py --base ../patch-runs --wide ../wide-runs --ct "$CT" --out ../wide_figure.png
```

[Source credits](../CT_DATA.md) · G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*, [Scroll 5 segment contributors](../S5_SHEETS.md), the fiber model authors and ScrollGT contributors. This cropped, resliced, contrast-windowed and annotated figure is provided under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
