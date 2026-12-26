# Review a GrowPatch TIFXYZ directly

Use this CPU tool if a recently grown strip starts to wander. It samples the public M7 surface prediction near your mesh and proposes small displacements, up to two scan voxels per vertex. Inspect the suggestion in VC3D before accepting it. The original directory stays intact.

## Try one patch

Use Python 3.12. Run from the repository root. For PHerc. 332 use scan 20251211183505 **L2 coordinates** at 9.596 µm. For PHerc. 139 use scan 20250728140407 **L0 coordinates** at 9.362 µm. Confirm the frame, the checked part and direction yourself. Scan metadata is sometimes missing. TIFXYZ scale describes sampling along the mesh.

```sh
python -m pip install -r continuation/production/requirements.txt
python continuation/production/local/native/ordinary.py "$PATCH" ./review ./cache \
  --scan 332 --checked-side left --approve-generation-one --download
```

PATCH is the native folder containing x.tif, y.tif, z.tif and meta.json. This example assumes you checked every generation-one cell in generations.tif, that those cells form a rectangle and that growth to review lies to the right. If the initial generation is irregular or absent, replace `--approve-generation-one` with `--box ROW COL HEIGHT WIDTH` for a checked rectangle in the **original** grid, zero-based. For example, `--box 50 32 10 10` approves rows 50–59 and columns 32–41. Use the actual indices of your checked area. Choose left, right, top or bottom for the checked side. Neither the orientation of the scroll nor the displayed camera rotation changes those indices.

1. Compare `review/candidate/` with the original in your CT viewer. `shift_vox.tif` shows displacement in voxels at the native grid positions. The M7-only run also writes an identical `smooth/` copy for comparison with the research option.
2. Check `audit.json` for the scan, bias, applied count, maximum shift and chunk hashes. A missing audit means the run is incomplete. `short_or_missing` leaves the mesh alone. Avoid treating an unchanged surface as evidence of correctness.
3. Check whether the surface stays on the desired layer, including where the sheet splits into layers. An edit can pull a good fit away. Restore the original whenever you are unsure.

The tool protects generation values of one or less and zero-mask cells even outside an approved rectangle. It accepts `generation`, `generations` and `mask` with either TIFF extension (`.tif` or `.tiff`) in any letter case. It refuses duplicate channels for the same role. The published comparisons used `generations.tif`. Synthetic tests cover the alternate filenames.

No GPU, model training, benchmark masks, CT volume or reference mesh is required for the default. The download flag fetches just the M7 header and interpolation chunks. The server sees chunk indices. No geometry is uploaded. For offline reuse, omit the flag and keep the same cache. Pass a previous audit with `--pins` to check that every requested chunk matches. Otherwise the first run records observed hashes. Use a new output path every time. For compressed TIFFs install imagecodecs if your tifffile build needs it.

### Scope

The input is a float32 grid with a square step of 3–25 voxels, complete −1 triplets for missing positions and top-left TIFF orientation. The program checks one local region. It inscribes a central square in the approved strip, resamples at 47.46 µm and examines up to one square of growth on the chosen side. Both axes need at least 20 analysis samples. At the usual 20-voxel step on PHerc. 332, a 10 × 10 checked square and 10 columns of valid growth work. Larger seeds use at most 80 analysis samples across. Unknown sidecars or incompatible channels can cause refusal. Keep the full original. The review copy receives a new bounding box and drops the old UUID and stale area values on edits. Native grid offsets, holes, protected generation cells and supported labels are preserved. The guard checks local triangle reversals and stretch. It cannot exclude all self-intersections or identify the correct sheet.

### What we measured on the first 53 windows

The [original freeze](https://github.com/waleed2247/papyrus-ridge-tracer/commit/fff5bd73742f62831972f784351707d34fd70360) specified a two-forecast CT edit and a separate native M7 control. The CT edit failed. We selected the M7 control for the ordinary command **after** that comparison and [locked it for the additional 88](https://github.com/waleed2247/papyrus-ridge-tracer/commit/20460ff60ea72ceb27fde16fd3cf276418a96082). Every number below uses all 1,600 growth sites per short PHerc. 332 window. These were already familiar sites, 10 ATLAS and 43 automatically derived graph references.

| Method | Errors / 84,800 | Mean score | Connected mm² | Failed windows |
|---|---:|---:|---:|---:|
| Original GrowPatch | 3,437 | 91.335 | 174.005 | 5 |
| Native M7 smoothing | 3,152 | 92.329 | 174.833 | 4 |
| Native smoothing plus CT | 3,809 | 90.972 | 173.144 | 5 |
| Earlier registered smoothing | 3,071 | 92.810 | 175.045 | 2 |

The default fixed 293 reference sites, damaged eight and introduced no new failed windows. Error counts improved on 16, tied on 36 and worsened on one (fresh_005, six extra errors). Only fresh_021 crossed from failure to pass. Mean score fell in seven cases. The CT step changed two patches. Compared with native smoothing it lost 440 sites on fresh_006 and 217 on fresh_008, fixing none. It caused a new failure on fresh_006. We retain `--experimental-ct` solely for research and replay. Do not apply it automatically.

An error is a reference site without coverage or at least half the nominal layer spacing away in the normal direction. A failed window exceeds 10% errors. Connected area sums reference quads linked to the checked edge, in mm². All 53 had full growth coverage before filling. The alternative global calculation changed one raw label and no native labels. These are internal measurements of agreement with a surface. Physical identity, time saved and results on a whole scroll remain open.

[Default tables](default53) · [CT experiment](experimental53) · [Geometry check](geometry53.csv) · [Replay and credits](REPLAY.md)

### Did the default repeat on 88 further windows?

**Yes, with a small gain.** The default passed the [predeclared test](CONFIRM.md) on another 88 GrowPatch runs. All three groups had fewer errors, higher mean score, more connected area and no new failed windows. These locations come from 80 public graph meshes on the same PHerc. 332 scan. They were used in earlier CT experiments. There are no exact shared vertices with the initial 53. Nevertheless, 1,146 of 281,600 seed and target vertices are within two nominal grid steps of the earlier cases. Treat the windows as related.

| Group | Cases | Raw errors | Native M7 errors | Net saved | Connected gain |
|---|---:|---:|---:|---:|---:|
| Graph 5500 | 24 | 1,347 | 1,326 | 21 | 0.049 mm² |
| Next 5500 | 32 | 2,267 | 2,168 | 99 | 0.243 mm² |
| Next 4500 | 32 | 2,407 | 2,335 | 72 | 0.152 mm² |
| Total | 88 | 6,021 | 5,829 | 192 | 0.444 mm² |

The mean score rose from 93.965 to 94.419. Failure count fell from ten to nine. Of 140,800 target sites, 255 improved and 63 worsened. The number of uncovered sites rose by 36, while distant sites fell by 228. Every raw extension covered the target before filling. These two coverage measures describe different stages.

Fifteen patches had fewer errors, 69 tied, and four got worse. Seven scores fell. The largest regression was next_5500_004 with 27 extra errors. The only rescue was next_4500_013, from 170 errors to 143. A second registration and geometry calculation agreed on all 281,600 pass or fail labels across both arms. Neither calculation verifies a human reading or physical sheet identity.

![Corrections and regressions from the 88-case test](confirmation.svg)

[All cases](confirmation88/cases.csv) · [Paired changes](confirmation88/paired.csv) · [Scores](confirmation88/summary.csv) · [Geometry](geometry88.csv) · [Replay](REPLAY.md)

### If you try it

What happened when you opened the output? A report of one correction you would keep or undo is helpful. Please include the scan level, grid step, checked side and any error text. A useful time comparison records the edits and minutes to finish two similar patches, with and without assistance, then checks both results independently. Share only material you have permission to share.
