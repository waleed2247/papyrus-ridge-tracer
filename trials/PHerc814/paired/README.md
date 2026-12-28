# PHerc. 814 · Can a better CT match lead to a worse repair?

**Yes, when the reference is the existing public mesh.** On the eight matched controls, a correction guided by higher-resolution CT made the reconstructed coordinates less accurate in seven cases. The same method passed the image-based criteria in a separate group of eight natural gaps, six of which could be measured completely. The original geometry-only method remains the default.

[Download the offline benchmark](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/paired/PHerc814-Benchmark.zip) · [Open the comparison locally](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/paired/PHerc814-Paired-Review.html) · [Case data](https://github.com/waleed2247/papyrus-ridge-tracer/blob/main/trials/PHerc814/paired/cases.csv) · [Run your own method](https://github.com/waleed2247/papyrus-ridge-tracer/blob/main/trials/PHerc814/paired/BENCHMARK.md)

Waleed (@waleed2247) · 28 December 2026 · AI-assisted implementation and separate numerical verification

## Why this matters for unwrapping

A hole has no known answer. To check how much to trust a proposed fill, we digitally removed the **same shape** out of a nearby intact part of the same mesh. This gives a direct test of whether the method reproduces the original coordinates. It also exposes cases where a visually appealing measurement is misleading.

Take pair 02. In the masked patch, the correlation of the CT depth profile with the surrounding papyrus rose from −0.118 to 0.383. Texture agreement across the seam also rose. Yet the largest positional error went from 28.9 to 45.4 µm, crossing the benchmark's 38 µm limit. A tool that accepted the proposal on both image scores would have lost a previously passing patch.

![Natural gap and paired error maps for case 02](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/paired/paired.png)

*Pair 02 illustrates the first lost pass in numerical order. The natural gap and the control are different locations. The right-hand maps compare both proposals to the same withheld coordinates. All eight pairs appear in the viewer.*

## Results

| Equal-weight comparison | Ridge | CT correction |
|---|---:|---:|
| Natural gaps, fine profile correlation on six complete cases | 0.0659 | 0.3226 |
| Natural gaps, seam agreement on six complete cases | 0.0633 | 0.0939 |
| Natural gaps, seam agreement on all eight | 0.1177 | 0.1299 |
| Controls, mean distance to the original mesh | 8.70 µm | 13.24 µm |
| Controls, mean absolute normal error | 7.92 µm | 12.58 µm |
| Controls, mean of the eight maximum errors | 22.85 µm | 35.67 µm |
| Controls with every hidden point within 38 µm | 7/8 | 5/8 |
| Individual control vertices within 38 µm | 273/276 | 272/276 |

**Natural gaps.** The measured improvement in mean fine correlation at −6, 0 and +6 µm offsets was +0.1906, +0.2567 and +0.2198. All six complete cases improved at zero offset. N05 and N07 lacked one and four complete rim profiles respectively. The secondary shared-profile comparison across all eight rose from 0.0521 to 0.3425. This secondary comparison cannot substitute for complete coverage. Mean native seam agreement improved, although two individual seams deteriorated.

**Controls.** H03 was the only case with lower mean reference error. H02 and H05 lost a pass, H04 failed with both methods, and no failure became a pass. All three segments had worse mean error. All six fully covered controls improved on fine profile correlation (0.0242 → 0.3912 on average). Five of those six became less accurate against the reference. Including H04 and H06 on shared profiles gives eight correlation gains and seven positional losses. Four of the five controls that improved on seam agreement had worse mean position error. A public automated surface can itself cross the wrong layer. These results show disagreement between two measures. They do not tell us which surface carries writing.

**Decisions.** The natural-gap test passed. The separate positional test failed. No repair was applied or approved. No inference about ink, readable text or saved operator time was made. The [earlier experiment](https://github.com/waleed2247/papyrus-ridge-tracer/tree/b8e8e12f42b5854e54768e775cecef93e7c71071/trials/PHerc814) remains inconclusive on its original pilot and failed its supplementary adoption criteria. We keep the studies separate.

## Study design

Eight natural gaps N01–N08 remained inside the earlier radius limit of 0.70 after the preceding seven sites were removed. These are new windows on three previously studied 2025 auto-grown meshes. Each was matched to the nearest eligible intact 11 × 11 control H01–H08 on its own mesh, using a fixed integer offset order and the original hole pattern. Each set contains 276 missing or hidden vertices. The minimum distance between any two new sets of Ridge grid vertices was 0.581 mm. Density and spatial correlation preclude treating individual points as independent trials.

Ridge proposes the original geometry from the intact vertices of the 9.362 µm scan. The fixed correction uses depth profiles from 2.399 µm CT and moves only proposed vertices by less than 24 µm along the local normal. Both predictions were locked before scoring hidden coordinates or fine CT. The 1.129 µm scan tests similarity to surrounding tissue. A complete case requires both registrations, all rim and interior profiles at all three offsets and the geometry checks. Independent software re-evaluated selection, fixed coordinates, registration, trilinear sampling, profile correlations and native texture. The three previously examined segments are shared with the preceding experiment. The plan and prediction locks are local Git records without third-party timestamp certification. No human adjudication was available.

The original seam statistic includes zero-valued CT. A recheck of the earlier cases suggested that some pairs were especially sensitive to zeros. Before collecting the new scans we added a secondary check that removes a pair whenever a zero contributes to either 17 × 17 texture window in either placement. Of 2,884 natural-gap pairs, 2,526 remained. Mean agreement rose from 0.1534 to 0.1604 with four gaps improving. For N07, excluding affected pairs reversed the individual gain. Zeros may represent clipping, masking or real low values. This check cannot change acceptance.

## Use the benchmark

Download the ZIP, extract it and see compare814/README.md. The scorer accepts TIFXYZ or NPZ and reports refusals. To test the supplied baseline with Python, NumPy and tifffile, run these commands from the extracted directory.

```sh
python -B compare814/benchmark.py export masked --format tifxyz
python -B compare814/benchmark.py export baseline --format tifxyz --example ridge
python -B compare814/benchmark.py score baseline
```

The package includes the eight masked inputs, targets, all sixteen prediction pairs, a compact cache of the sampled CT corners and two scoring implementations. Full offline replay uses the pinned dependencies and takes no volume downloads. See [REPLAY.md](https://github.com/waleed2247/papyrus-ridge-tracer/blob/main/trials/PHerc814/paired/REPLAY.md). The viewer is self-contained. Save the HTML and open it in a browser. The released answers make these development controls. For a genuinely blind test of a new method, reserve different sites.

## Credits and terms

[Giorgio Angelotti et al., Vesuvius Challenge data and citation](https://scrollprize.org/data#how-to-cite). PHerc. 814 scans 20250804134230, 20260309142202 and 20260521123630. Source segment IDs 20250926051122, 20250928235953 and 20250930083742. Derived data include cropped XYZ, transformed coordinates, masked patches, resampled CT surface images, selected voxel values and overlays under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Original software uses the MIT licence. [Ran / CT Mend](https://github.com/eddieran/vesuvius-ct-mend/tree/2e95fcde6d2c56e4945c953ba44e335b6963acee) provided the native seam comparison convention. CT Mend and [Recordline / Gapfill](https://github.com/ARaggedyHeart/tifxyz-gapfill/tree/be7ac6cc0cbceb7043df73731e21bee76b9fc764) were compared in the original pilot only.
