# How a small shift changes a path's annotation match

![Two oblique CT sections before and after refinement. Scroll 5 seed 310 gains a two-voxel match. Scroll 3 seed 1418 loses one.](center_plate.png)

Teal and gold mark the original and proposed positions of one node. The pink cross marks their shared nearest sample from the hand-traced fiber. The ring has radius two voxels. Each pair uses the same CT plane, crop, contrast and scale. Neither shift is exaggerated.

- **Scroll 5** · `s5_13497_01497_02497_256`, CT rank 4. The starting node of seed 310 moves 0.448 voxels. Its distance to the reference falls from 2.035 to 1.609 voxels. The original path missed the endpoint requirement.
- **Scroll 3** · `s3_04494_00994_01494_512`, CT rank 3. The fourth node of seed 1418 moves 0.513 voxels and crosses the threshold in the other direction. Across the path, support falls from 71 of 77 samples to 67 of 75. Both endpoints still pass, but fewer than 90% of the proposed samples qualify.

Whole-path results use the [two-voxel annotation test](review/CENTERS.md). We chose these examples after comparing outcomes in [the ten highest CT-ranked paths per held-out cube](scores/profiles.json). One displayed point cannot establish a whole path's correctness. The rank refers to the original review queue. Node numbers count from one within each path.

## Display and reproduction

The three measured points define the oblique plane, so their displayed separations preserve the three-dimensional distances. Both rows use 34 pixels per voxel. The white bar spans 7.91 µm. Grayscale shows one trilinearly interpolated plane from the 8-bit CT, windowed at the in-bounds 1st and 99th percentiles. Hatching marks the region outside the Scroll 5 cube. Marker size is for visibility. The printed distances are computed before rendering.

From the repository root, use [the pinned environment](REPRODUCE.md), Pillow 13.0.0 and the regular and bold DejaVu Sans fonts. Set `GT` to the pinned ScrollGT checkout and use a fresh output path.

```sh
python -m pip install Pillow==13.0.0
python fetch_ct.py --out ../ct s5_13497_01497_02497_256 s3_04494_00994_01494_512
PYTHONPATH="$GT/src" python center_plate.py --gt "$GT" --ct ../ct --out ../center_plate.png
```

The script rebuilds the two full Ridge exports by default. To reuse [verified NML files](review/CENTERS.md), append `--nml-dir DIR`. It checks queue membership, recomputes both whole-path outcomes and verifies that each node pair shares one unique nearest reference sample.

[Source credits and licensing](CT_DATA.md) · Scroll 3 uses EduceLab-Scrolls, © EduceLab/The University of Kentucky. Scroll 5 uses Vesuvius Challenge – CT Scans of Herculaneum Papyri. These cropped, resliced and annotated views are provided under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
