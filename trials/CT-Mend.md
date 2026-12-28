# PHerc. 814 · Why gap 25 deserves another view

[Download the interactive viewer](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/CT-Mend-814.html) · [Original CT Mend demo](https://github.com/eddieran/vesuvius-ct-mend/tree/2e95fcde6d2c56e4945c953ba44e335b6963acee) · [Methods and credits](README.md)

Save the HTML file and open it locally. If you see source text, use Save As. Toggle the contours or step through seven planes in each of XY, XZ and YZ. Each set keeps the in-plane coordinates fixed. Green shows CT Mend and amber shows Gapfill.

**Keep export on hold.** At Z 3159 the maximum contour separation is 23.54 voxels. The two surfaces cross the vertical line at X 4317, Y 2985 only 1.07 voxels apart in Z. These measurements describe different directions and spatial extents. A shallow intersection can amplify a small displacement. Neither number identifies the correct sheet.

![Raw XY and overlaid contours at Z 3159](xy.png)

**Turn the view through 90 degrees.** At Y 2985 the lines approach the same bend. Following the writing face through it remains uncertain. A useful addition to the original viewer would be a fixed cursor linking all three orientations as the reviewer steps through the warning.

![Raw XZ and contours at Y 2985](xz.png)

## What reproduced

The unchanged online demo and offline replay ran on Linux x86-64 with CPython 3.11.18 and the upstream repair.lock. Each reported 720 matching CT bytes, 144 complete paired sections, three planes above the ten-voxel guide, and no export. The decision, plane and report JSON files matched byte for byte between runs. Maximum corresponding-vertex displacement was 5.55345 voxels. The row/column test peaked at 28.77937 voxels. Both directional and XY checks blocked export.

## Additional measurement

| XY plane Z | Peak separation (voxels) | Reported focus X, Y | CT Mend crossing Z | Gapfill crossing Z | Absolute Z difference |
|---|---:|---|---:|---:|---:|
| 3157 | 16.009 | 4310, 2974 | 3158.172 | 3159.598 | 1.425 |
| 3158 | 19.362 | 4313, 2980 | 3159.238 | 3161.098 | 1.861 |
| 3159 | 23.541 | 4317, 2985 | 3160.147 | 3161.217 | 1.070 |

[The calculation](cuts.py) intersects a vertical line through each reported focus with the two triangle sets in the original viewer. Barycentric interpolation yielded one unique crossing per mesh at those three locations. Differences use unrounded values. The focus moves in the table. The downloadable viewer stays centred around the last focus to aid comparison.

This is an AI-assisted software replication with a separate geometric calculation. No expert approval or assessment of reading accuracy is claimed. Credit to Ran / eddieran, Recordline contributors and Giorgio Angelotti et al. for the Vesuvius Challenge scan. [Data and derived views · CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
