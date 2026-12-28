# Repair a small, suspect region of a TIFXYZ surface

## Surface Studio

**[Read the visual brief (PDF)](Papyrus-Ridge-Brief.pdf)** · [Existing gaps and failures](FIELD.md) · [Download the real Paris 4 comparison](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/patch_fill/real-gap.html)

Open the downloaded HTML locally to inspect the single missing vertex and its surroundings without installing anything. To try the interactive tool, clone the repository or extract the full source archive. From `continuation/patch_fill` in a Python 3.12 environment run

```sh
python -m pip install -r requirements.txt
python studio.py
```

Choose **Try Paris 4 offline** and then **View saved CT**. The demo recomputes the proposal and checks its hash before showing the saved comparison. It cannot export. For a live case use a desktop Chromium browser, one tab, and trusted input. Stop the local server with Ctrl+C.

![Offline Paris 4 example showing the original gap and its proposed fill](studio.png)

1. Select the native scan and choose the original plain folder containing only meta.json, x.tif, y.tif and z.tif, up to 256 MiB. Never strip extra channels or protection masks. Confirm the scan independently when metadata lacks a volume ID. The server works on a temporary snapshot. Reload if the source changes.
2. Choose an isolated gap or enter a zero-based centre and inspect the input. The default fills only missing points. Full replacement discards all 49 interior values and is for independently identified redraws only. Check both rings on the same sheet in your CT application before confirming.
3. Preview the geometry, then load CT. This requests public scan blocks for the surrounding location. The mesh stays on loopback. Use the raw views and inspect more slices externally. Reject uncertain joins, sheet or face. Only after review, download a ZIP with a separate full surface and two receipts. Keep the original.
4. [Report your experience](FIELD.md#independent-field-reports-wanted), including any refusal. The tool found 12 isolated gaps in 11 public surfaces. Only one passed geometry checks. None has expert confirmation.

## Whole-patch method


An unwrapper has found a bad spot, can follow **two good rings all the way around it**, and wants a starting surface instead of redrawing 49 points. Papyrus Ridge fits a 7 × 7 replacement from those rings. Inspect the candidate against CT, optionally supply one XYZ point at the centre, then keep or discard it. Accepting a proposal writes a separate full-size TIFXYZ. No GPU, tracking model or annotation file is needed.

**[Inspect six examples in the offline viewer](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/patch_fill/PHerc-Patch-Review.html)** · [Try a proposal](#try-a-proposal) · [Frozen plan](PLAN.md) · [Reproduce](#reproduce) · [Detailed scores](results.json)

Save the HTML file and open it locally. The same CT appears in all three lower panels. Turn outlines off, follow the band from both sides, then compare the three slices with outlines on. Use the dashed reference to see where the paths diverge. The examples are named, untimed and for inspection. Notes export locally.

## Experimental CT alignment and boundary checks

The [opt-in CT workflow](ct_align/) adds a bounded normal adjustment, records weak rim locations and blocks export on warnings. It uses separate commands and leaves the original workflow unchanged. If you are taking the masked review, finish it before reading the trial results.

## What the comparison measures

We hid the central 7 × 7 vertices of intact regions in **real public meshes**. A pass requires all 49 XYZ positions to be within 38 µm of their original grid positions. This is a demanding interpolation test. A public mesh can be smooth and still miss the sheet. The score gives no licence to accept a repair automatically.

| No centre guide | Tiles | Villa inpaint | Harmonic | Minimum bending | Ridge | Median worst error, Villa → Ridge |
|---|---:|---:|---:|---:|---:|---:|
| PHerc. Paris. 4, seven held-out GPs | 3,048 | 558 | 225 | 942 | **1,927** | 60.4 → 32.0 µm |
| PHerc. 1667, one interior region | 7,491 | 912 | 505 | 2,651 | **5,541** | 72.3 → 26.9 µm |

Both predeclared criteria were met on each scroll. The baseline is the [actual Volume Cartographer kernel](VILLA_BASELINE.md) for the optional export setting `vc_tifxyz2obj --inpaint`. Each method received the same masked tile. This comparison says nothing about speed or accuracy against GrowPatch or a whole unwrapping pipeline.

| Paired result for Ridge vs Villa | Paris | 1667 |
|---|---:|---:|
| Changed a fail into a pass | 1,457 | 4,767 |
| Changed a pass into a fail | 88 | 138 |
| Increased maximum error, including within the same category | 418 | 537 |
| Maximum over 100 µm, Villa → Ridge | 436 → 57 | 2,033 → 57 |
| 95th percentile of maxima, Villa → Ridge | 132.0 → 75.9 µm | 158.6 → 64.9 µm |
| Median maximum displacement along the reference normal, Villa → Ridge | 59.8 → 31.5 µm | 70.9 → 25.9 µm |

Ridge had one triangle with nonpositive orientation relative to the reference, on 1667 at tile origin (128, 7716). Villa and minimum bending had the same disagreement there. The reference quad itself folds. It remains in the counts. With **one exact centre position** supplied to both, the pass counts were 2,341 vs 1,097 for Paris and 6,855 vs 1,779 for 1667, Ridge vs Villa. This is an ideal guide experiment. A human picking a point could make a different choice.

The geometry checks added after scoring refused 13 of 10,539 no-guide candidates, including three passing cases. **111 of the 114 misses above 100 µm passed these checks.** Treat them only as checks for malformed grids. A coherent shape can still leave the sheet.

## Where the mesh score fails

The selection rule fixed three examples per scroll, nearest the median reduction in maximum error and the two extremes. A large improvement can leave a bad surface. Both largest gains still failed 38 µm. The public 1667 target visibly crosses dark space in the gain case. The loss below shows Ridge cutting inside a bend. Inspect the underlying CT before attributing a difference to the writing face, a true sheet switch, a tear or reference error.

| Surface and matching XY | Typical change | Largest reduction | Largest increase |
|---|---|---|---|
| Paris | [89 → 63 µm](paris-typical.jpg) | [281 → 76 µm](paris-gain.jpg) | [71 → 193 µm](paris-loss.jpg) |
| 1667 | [63 → 20 µm](1667-typical.jpg) | [319 → 77 µm](1667-gain.jpg) | [83 → 168 µm](1667-loss.jpg) |

![Paris typical example with the two repairs, reference and XY section](paris-typical.jpg)

![PHerc. 1667 example where Ridge cuts inside a bend](1667-loss.jpg)

Top panels sample the scan on each surface with a shared contrast window. The box includes the joins. Black can include missing mesh context. Bottom panels show the common horizontal plane with triangle intersections. The bar spans 0.5 mm. Paris uses 7.91 µm CT and 1667 uses level 2 at 9.596 µm. XY pixels are resampled at 8 µm. The two neighbouring planes are about 48 µm either side. The central plane can miss the worst vertex. See [scan sources](ct_sample.py) and [chunk checksums](scans.json).

## Try a proposal

Use a clone of the repository. From `continuation/patch_fill`, use Python 3.12 and a fresh working directory. The following fetches the public reference meshes, about 105 MiB. It does not fetch full volumes. The commands use a known location from the first example for a software walkthrough. **On a live patch only select a region you would otherwise redraw in full.** The interior can contain valid points. The replacement discards all 49, including those that are good.

```sh
python -m pip install -r requirements.txt
W=$(mktemp -d)
python fetch.py "$W"
M="$W/meshgp/20231016151002"
```

Check the rim against the original scan first. The fixed rows and columns are the two outside rings of the 11 × 11 grid centred at zero-based row 173, column 736. Confirm that both connect to the intended sheet and face. If the error reaches the edge, **stop**. This tool cannot recover a lost boundary.

```sh
python propose.py "$M" "$W/review" --center 173 736 \
  --scan 20230205180739 --level 0 --pitch-um 7.91 --checked-rim --replace
python preview.py "$M" "$W/review" "$W/preview-cache"
```

Open `$W/review/preview.html` for input, CT intensity change and candidate, with a raw XY view. This optional script fetches public CT chunks for the two named scan IDs only. The image difference also responds to missing input data. Use the unwrapping application to examine additional planes and the writing face. The proposal is a standalone `candidate.tifxyz` plus `review.json` with coordinates, file hashes and a count of original vertices replaced. A second proposal with `--guide X Y Z` in native voxel units needs a new output directory. Omit `--replace` when all 49 entries are missing. Missing coordinates must be full -1 triplets.

Only after checking the candidate and **both joins and the entire perimeter** in CT, save a new copy if it is useful. Skip this step for an uncertain result.

```sh
python accept.py "$M" "$W/review" "$W/repaired.tifxyz" --reviewed-in-ct
```

The full copy requires a plain directory with meta.json and x.tif, y.tif, z.tif only. Keep protected channels and masks intact. Extra files block acceptance. The tool verifies the source, recomputes the proposal, assigns a new UUID, updates bounds and checks the full grid on readback. It refuses to overwrite. Allow RAM for several copies of the full mesh. Complex project metadata, sidecars and downstream assets are outside this workflow. Import and inspect the new copy separately before using it downstream. We tested file round trips, with no human VC3D acceptance study to date.

The second example uses `$W/mesh1667`, centre 243 8458, scan 20251217075048, native pitch 2.399. Use approximately square grids, median step 130–200 µm. The two tested grids are around 160 µm. For unknown scans the caller must establish the coordinate frame. A scan name supplied at the command line cannot resolve missing metadata. There is no general collision, sheet identity or recto test.

## Study design

The [plan](https://github.com/waleed2247/papyrus-ridge-tracer/commit/331c5eac729d95b0a15a0647bc446d1190d307f6) preceded fitting. The [prediction digests](https://github.com/waleed2247/papyrus-ridge-tracer/commit/9342707fbe3d1842c6d3374f93b060fd9e19314c) preceded scoring. The linear model learns residuals from minimum bending after removing the affine part of the rim. It uses the same coefficients for X, Y and Z. The [two fitted maps](fit.py) are included for direct use. CT is used only in review. Training used 3,542 tiles from the first three GP segments in time order.

Following Sean's advice about overlapping annotations, we removed vertices from **both** segments within 250 µm of another GP segment's vertices. This removed 2,990,060 of 4,631,259 valid vertices ([counts](counts.csv)). This conservative guard can remove different sheets that lie close together and can miss imperfectly aligned duplicates. It selects for easier regions. All 121 grid positions had to survive. The 1667 sample uses one interior rectangle, rows [128, 500) and columns [6000, 8500). The source may already be smoothed. Nearby tiles are correlated. These are two scrolls and a small number of source surfaces.

| Held-out Paris segment | Tiles | Villa passes | Ridge passes |
|---|---:|---:|---:|
| 20231012184424 | 368 | 100 | 246 |
| 20231016151002 | 1,023 | 194 | 650 |
| 20231022170901 | 1,474 | 222 | 935 |
| 20231031143852 | 20 | 2 | 5 |
| 20231106155351 | 8 | 2 | 4 |
| 20231210121321 | 154 | 38 | 87 |
| 20231221180251 | 1 | 0 | 0 |

Post hoc sensitivity across both scrolls, maximum thresholds of 25, 50 and 75 µm respectively, gives 4,268, 9,024 and 10,173 Ridge passes against 322, 2,938 and 6,033 Villa passes. Neither a threshold sweep nor this sample size proves physical accuracy. No naturally broken region was scored. It remains unknown how often a damaged production mesh has a usable two-ring boundary.

## Reproduce

Use the install and fetch commands above, then install [Villa build dependencies](VILLA_BASELINE.md) to compare with the original implementation. No compiled Villa code is bundled. Use fresh masks, tiles and panels directories, separate from the preview cache.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python gp_masks.py "$W/meshgp" "$W/masks"
python tiles.py "$W" "$W/tiles"
python fit.py "$W/tiles"
bash build_villa.sh
python villa_run.py "$W/tiles" 3
python evaluate.py lock "$W/tiles"
cmp lock.json "$W/tiles/lock.json"
python evaluate.py score "$W/tiles"
cmp results.json "$W/tiles/results.json"
python check.py "$W" "$W/tiles"
python test_accept.py "$W" "$W/tiles"
python panels.py "$W" "$W/tiles" "$W/panels"
cmp scans.json "$W/panels/scans.json"
python gallery.py "$W/panels" "$W/review.html"
```

A clean local replay matched all hashes and the full result table. The two test programs exercise actual public tiles, both guide modes, eight proposal exports, refusal paths and full-copy integrity. The per-method rows are in `$W/tiles/cases.csv` (84,312 rows). Solver versions, BLAS and hardware can change hashes. Investigate any difference before claiming exact reproduction. The three-worker Villa benchmark took about 139 seconds here. The separate fit and matrix prediction step took under two seconds. These local CPU observations exclude human effort, setup, downloads and CT. The CT examples require about 413 MiB of decoded cache.

## What would change our recommendation?

A practitioner should nominate consecutive real defects before seeing suggestions. Log all of them, including unrepairable rims. Compare ordinary repairs with assisted repairs across comparable regions using a balanced assignment, with operators unaware of the other result. Include inspection, rejection, rework and export time. Have a separate reviewer judge the finished surfaces in CT without the method names. Report accepted writing-face area per operator hour alongside wrong sheet, same-sheet face drift, broken joins and unresolved cases. Keep repeated regions clustered by scroll and operator. Until then this is an experimental starting point.

## Credit

Waleed ([@waleed2247](https://github.com/waleed2247)), with AI-assisted development and evaluation. Thanks to Sean for pointing out GP overlap and the 1667 outer wraps, to the Vesuvius Challenge annotators and mesh contributors, and to the Villa authors. Original code uses the repository [MIT licence](../../LICENSE). See the [upstream Villa licensing and build notes](VILLA_BASELINE.md). CT-derived views and fitted coefficients are separate under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Views are cropped, resampled, contrast-windowed and overlaid. Paris scan data were obtained from EduceLab-Scrolls, © EduceLab/The University of Kentucky, [Parsons et al.](https://doi.org/10.48550/arXiv.2304.02084). For 1667 credit G. Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite). [GP mesh URLs](fetch_gp.py) · [1667 mesh URL](fetch.py). Original meshes and raw volumes are excluded.
