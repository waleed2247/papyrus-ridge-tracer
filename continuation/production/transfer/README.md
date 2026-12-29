# A fixed GrowPatch correction on a second scroll

**The correction removed a net 258 errors from 16,000 ATLAS growth sites on PHerc. 332.** Two windows that failed before the edit passed afterwards. One of ten lost connected area. The second group of 43 graph windows showed a smaller benefit and four area losses. These are **1.90 mm extensions**. Only [PHerc. 139](../README.md) has been tested at 15.2 mm.

[Plan fixed before the runs](https://github.com/waleed2247/papyrus-ridge-tracer/blob/60104060a4be49c33c0518f5ac7d0ff637788c40/continuation/production/transfer/PLAN.md) · [Case manifest](cases.csv) · [All pairs](paired.csv) · [Per-method counts and coordinate hashes](counts.csv) · [Run one correction](../../../RESEARCH.md#run-one-registered-surface) · [Place a guide at a split](divergence/README.md)

## What changed on the same meshes?

Each number compares a fresh VC3D GrowPatch run with one pass of the [unchanged smooth correction](../coherent.py) on its registered output. No hand guides. All 53 runs reported 100% growth coverage before bridging. All preserved the checked strip. There were no solver failures or calibration refusals. The runs covered every target site, but the scoring search could still fail to find a corresponding surface.

| Reference | Windows | Mean score | Errors | Failed | Connected reference area, mm² | Fixed / damaged sites |
|---|---:|---:|---:|---:|---:|---:|
| ATLAS lower band | 5 | 78.35 → 81.00 | 536 → 483 | 0 → 0 | 16.025 → 16.193 | 64 / 11 |
| ATLAS upper band | 5 | 73.44 → 80.68 | 708 → 503 | 2 → 0 | 16.210 → 16.822 | 206 / 1 |
| **ATLAS combined** | **10** | **75.90 → 80.84** | **1,244 → 986** | **2 → 0** | **32.235 → 33.016** | **270 / 12** |
| Graph | 43 | 94.93 → 95.59 | 2,193 → 2,085 | 3 → 2 | 141.770 → 142.029 | 140 / 32 |

Both groups separately met all four conditions in the plan. Mean score and summed connected area increased, errors fell and failed windows did not increase. The stricter per-window criterion of higher score, no more errors and no less area held on **8/10 ATLAS and 24/43 graph** windows. The [full totals](summary.csv) include ties. The ATLAS bands are subdivisions of the same ten.

![Each of the 53 windows with its net errors removed and connected area change. Five windows lost area.](all.svg)

## The losses and the limits

* The ATLAS gain was concentrated in the upper band. Cases atlas_5500_002 and atlas_5500_003 improved from 248 and 187 errors to 141 and 149 respectively. On atlas_4500_002, the score rose while errors increased from 124 to 131 and connected area fell 0.0232 mm². A higher mean score can conceal local damage.
* On graph windows, area increased on seven, fell on four and tied on 32. The losses were fresh_003, fresh_005, fresh_022 and fresh_040. The largest was fresh_005 with 14 additional errors and 0.0371 mm² lost. Only fresh_021 crossed into passing. Cases fresh_008 and fresh_014 remained above 10% errors.
* A sensitivity check after scoring gives the following counts of failed windows. The underlying error totals do not use a window cutoff.

| Maximum error share | ATLAS failures | Graph failures |
|---|---:|---:|
| 5% | 8 → 6 | 6 → 6 |
| 7.5% | 5 → 5 | 5 → 3 |
| **10% as planned** | **2 → 0** | **3 → 2** |
| 12.5% | 1 → 0 | 2 → 2 |
| 15% | 1 → 0 | 2 → 2 |

The second [geometry calculation](geometry.csv) searched globally for the closest triangle. It agreed on 169,599 of 169,600 labels. At row 22 of the first growth column on atlas_4500_002, the upstream local search marked one GrowPatch site uncovered. A closer triangle outside its search region passes. Global scoring would reduce the primary gain from 258 to 257 sites and from 0.781 to 0.779 mm². No window changes status. The planned upstream results stand. Both calculations were performed here.

[Recreate the matched CT views locally](ATLAS_VIEW.md) for atlas_4500_000, the first inventory entry. At z = 5214 on the 175 shared growth x coordinates, median absolute y error improved from 1.88 to 1.10 voxels. The 95th percentile worsened from 3.11 to 3.54. A slice is a diagnostic. The table uses all 3D growth positions.

## What counts as an error?

We use scan 20251211183505, L2 coordinates at 9.596 µm per voxel and 47.46 µm grid spacing. Each 40 × 40 seed grows by 40 columns in a padded 144 × 144 frame. Only seed positions and masks go to the upstream wrapper, along with the public normal grids and M7 prediction. The correction samples M7 at its own Zarr level 0. It requires 100 usable calibration votes, fades in at the seam and can move a weakly supported vertex using its neighbors. It never moves a vertex more than two voxels.

For each reference site the upstream scorer searches for a matching triangle. An uncovered site or absolute normal error at least half the nominal spacing (13 × 9.4 / 9.596 / 2, about 6.37 voxels) counts as bad. More than 160 of 1,600 fails a window. Score also gives partial credit within tolerance. Connected area sums physical reference quads with four passing corners linked by shared edges back to the first new column. It excludes the seed. Areas are summed per window and may overlap on the actual scroll.

These are previously studied windows. Selection used existing manifests and availability, with no changes after seeing these paired runs. ATLAS has two repeated group IDs and two missing IDs. The 43 graph references are automatic, related and potentially wrong. [Their earlier selection](../../joint/effort/README.md#what-was-frozen) came before uncertainty ranking. The groups cannot be treated as independent physical observations. This measures short-range transfer against meshes. Physical sheet identity, manual correction time, external reproduction and longer growth on this scan remain open.

## Replay

Check the arithmetic from this directory using only Python 3.12 with the standard library.

```sh
python audit332.py
```

For the full replay, start here in a clean Linux x86-64 Python 3.12 environment. The solver needs the [pinned VC3D AppImage](../REPLAY.md#run-vc3d-and-both-corrections). Use its download, SHA-256 check and extraction instructions only. Set APP below to that extracted AppRun. The PHerc. 332 inputs are staged by this replay. Allow several GB for the executable, environment, sparse ATLAS file, geometry and two prediction stores. The bounded cache includes 7,190 grids (822 MB) and 1,089 M7 chunks (377 MB). A partial store is only intended for these windows.

```sh
set -e
W=$(mktemp -d)
UP="$W/RectoLocalScrollSolvers"
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git "$UP"
git -C "$UP" checkout --detach 54435f432b755469c4214105037507f667dd18f9
python -m pip install -r ../requirements.txt pyarrow==25.0.1 imagecodecs==2026.11.11 PyYAML==6.0.3
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.10.0+cpu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
APP=/absolute/path/to/squashfs-root/AppRun
test -x "$APP"
python rebuild332.py "$W"
python prepare332.py "$W" "$UP" "$W/pairs"
python grids332.py "$W/grids" --download
python m7_332.py "$W" "$W/m7.zarr"
python grow332.py "$UP" "$W/pairs" "$APP" "$W/grids" "$W/m7.zarr" --jobs 3
python smooth332.py "$W/pairs" "$W/m7.zarr"
python score332.py "$W" "$UP" "$W/pairs" "$W/scores"
python audit332.py "$W/scores"
python geometry332.py "$W" "$UP" "$W/pairs" "$W/scores" > "$W/geometry.csv"
python plot332.py "$W/scores" "$W/all.svg"
for f in counts.csv paired.csv summary.csv; do
  diff -u "$f" "$W/scores/$f"
done
diff -u geometry.csv "$W/geometry.csv"
cmp all.svg "$W/all.svg"
```

The solver used VC3D e5707e4, RNG 0 and one thread per fit. Median reported solver time was 10.8 s and median cached correction time was 0.27 s per window, excluding setup. Exact coordinates can differ across systems. If they do, inspect the hashes and report the differences. No numerical discrepancy was removed from the paired results. For the CT figure, use WORK=$W, PAIRS=$W/pairs and OUT=$W in the [view instructions](ATLAS_VIEW.md).

## Credits

Giorgio Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite). Thanks to the Vesuvius Challenge contributors for the public M7 predictions, normal grids and [VC3D](https://github.com/ScrollPrize/villa/tree/e5707e413e61fc3e67af6b98ea5bd713fe0110d1), to [Qualzz20 for ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K) ([MIT notice](../../fibers/coverage/rescue/external/atlas_license.txt)), to the [graph surface contributors](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/) and to Mihajlo Nestorović for [RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). Code written with OpenAI Codex under the repository's MIT license. Original data terms including [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) apply separately to data and derived views.
