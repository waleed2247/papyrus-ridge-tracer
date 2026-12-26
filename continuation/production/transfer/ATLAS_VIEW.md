# Compare a matched CT section on PHerc. 332

This local renderer uses the first ATLAS case, `atlas_4500_000`. Run from the transfer directory after rebuilding the source workspace and fitting both surfaces. Set `WORK` to the directory containing `a45`, `PAIRS` to the directory containing the per-case run folders, and `OUT` to a writable directory. It requires NumPy, SciPy, Pillow, tifffile and DejaVu Sans regular and bold. Use `--font-dir PATH` if Pillow cannot locate the fonts.

```sh
python atlas_figure.py "$WORK/a45/atlas_4500_000" "$PAIRS/atlas_4500_000" \
  "$OUT/atlas-ct-332" "$OUT/atlas-demo.png" --preview "$OUT/atlas-small.png"
```

The first run requests the array header and exactly 24 [pinned CT chunks](atlas-ct.json), 48 MiB of image data. Add `--offline` to check a populated cache. The script requires new PNG paths. It refuses different fitted or reference coordinates, missing data or changed CT bytes. No CT intensities or coordinates are stored in this code or its pins.

* The surface views interpolate XYZ within each mesh triangle, then sample the same CT array by trilinear interpolation. They display the parameter grids, so local features may stretch. The dashed boundary separates 40 known columns from 40 target columns.
* The XY frame is fixed at z = 5214, the rounded median of the first growth column on the reference mesh. The full view and its boxed detail use the same slice, scale and display window in all three columns. The CT here is level 2 of scan 20251211183505 with 9.596 µm voxels. The scale bars use that pitch. Brightness maps the raw interval 15–195 to black–white.
* The line graph subtracts the reference y coordinate from each predicted y coordinate where the corresponding mesh triangles intersect that slice. It includes every shared integer x from 1246 through 1420 on the growth region, 175 points in all. It uses no gap filling. This diagnostic reflects one slice. Neither a projection onto y nor the brightness of an image establishes physical sheet identity. Use the full 3D evaluation for conclusions.

Giorgio Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data), PHerc. 332. Resampled and annotated imagery under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The [ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K) reference by Qualzz20 is MIT licensed. Keep the data credits with any derived figure.
