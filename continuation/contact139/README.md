# Twelve blind PHerc. 139 contact patches

**Two of twelve patches stayed within 4.5 voxels of the hand-traced fibre through 2 mm.** The median distance along the fibre to the first crossing was **0.63 mm**. [AndreasHad](https://github.com/AndreasHad04/) selected places where his own [VOLUTA PHerc. 139 v1.1](https://github.com/AndreasHad04/pherc139-unrolled) turns lost the fibre. This deliberately hard test cannot estimate failure rates across PHerc. 139 or give an unbiased comparison with VOLUTA.

We grew one CT surface from each point without seeing the continuation or being given a direction. We locked the geometry and the review order before seeing the scores. AndreasHad scored the submissions and inspected the CT strips. The table below summarises his readings with permission. These single-point patches are separate from the GrowPatch extension and timed review experiments.

[Plan before fitting](https://github.com/waleed2247/papyrus-ridge-tracer/blob/14805bdffb0bb3b5f08ebe7b2a409b7d06a68822/continuation/contact139/PROTOCOL.md) · [Locked solver before running](https://github.com/waleed2247/papyrus-ridge-tracer/tree/f178dcc9d5c89388af2f132dbce4fec828dd71b6/continuation/contact139) · [Archive and per-patch commitments](lock.json)

**[Local recovery follow-up](recovery/README.md).** After unblinding, the revised fit passed six of these twelve development walks. On 20 fresh registered walks, two gains and two losses left it tied at 6/20 with shorter mean retention. On another 20 walks the single-guide method produced no passes. [Replay both follow-ups from public data](recovery/PUBLIC.md). The original blind results below stand.

## Where the surface goes

AndreasHad walked along each Vesuvius Challenge hand trace and measured the nearest distance to a densely interpolated patch. **First over** is the distance along the fibre in mm to the first sample more than 4.5 voxels (42.1 µm) away. A later return does not erase a crossing. **+** marks a patch that ended in tolerance. All twelve walks were evaluable through 2 mm. A single fibre tests one path across a patch. It cannot establish the writing face, whole-patch accuracy or reading time.

| Start | First over (mm) | Held to 2 mm | CT strip reading by AndreasHad, summarised |
|---:|---:|:---:|---|
| 1 | 0.64 | No | Climbs the outer neighbour near 0.5 mm, returns to the contact near 1.5 mm, then leaves outward. |
| 2 | 0.99 | No | On the other face of the same sheet at the cutoff. Follows the inner neighbour near 1.4 mm. |
| 3 | 0.46 | No | Turns inward along loose fragments, follows a contact from 1.0 to 1.4 mm, then leaves inward. |
| 4 | 0.90 | No | Still on the outer face of its sheet until about 1.3 mm. Crosses to the outer neighbour at a compressed contact. |
| 5 | 0.15 | No | Briefly climbs the neighbour and returns by 0.3 mm. A possible layer split complicates interpretation after 1.1 mm. |
| 6 | 0.25 | No | Crosses onto the outer neighbour early and enters an open gap by about 1.1 mm. |
| 7 | 1.50 | No | Heads outward at a compressed contact. The precise crossing point is unclear. |
| 8 | 2.83+ | **Yes** | Stays on the sheet to the patch edge. The distance is a lower bound. |
| 9 | 2.55 | **Yes** | Stays on the sheet to about 2.4 mm, then follows a crest of the inner neighbour. |
| 10 | 0.62 | No | Enters a gap near 0.4 mm and reaches the inner neighbour near 0.9 mm. |
| 11 | 0.38 | No | Brief dip, then a split at 1.2 mm. The inner layer rejoins at about 2.8 mm. Sheet identity remains uncertain. |
| 12 | 0.19 | No | Takes the inner neighbour almost immediately where the sheets press together. |

**Where to inspect.** At starts 2 and 4, the measured crossing comes about 0.4 mm before the visible transfer to a neighbour. At start 9, the visible transfer comes about 0.15 mm before the measured crossing. Look on both sides of the warning in CT before moving the surface. These observations leave the original score unchanged.

### Can we ignore short excursions?

We checked this after receiving the scores. In the first uninterrupted run above 4.5 voxels, start 5 had just **3 samples** despite a visible climb onto the neighbour. Starts 4 and 2 had **6 and 28 samples** respectively while still on their own sheets. A minimum run length that kept the brief climb would also keep both same-sheet warnings. Samples are one voxel apart along the fibre. These counts describe the distance signal, not the physical length of a jump.

At start 11, a single sample reached 4.518 voxels. The next crossing was at 1.53 mm. AndreasHad's second check on surface triangles also gave 1.53 mm. We retained 0.38 mm under the original rule. Neither value gives a 2 mm pass.

## Did the frozen review order help?

- Our four highest priorities were 6, 2, 7 and 3. All four missed the 2 mm target. With ten misses in twelve starts, four random referrals would find 3.33 misses on average and all four would be misses in 210 of 495 choices (42.4%). This gives little evidence for the ranking.
- The separate OneSheet v0.19 cutter applied to **our** patches flagged eight and declined two. Those ten referrals included eight misses and both successes. The two patches it passed, 4 and 12, both missed the target. This diagnostic did not change any submitted geometry.

## Replay the score

The submitted archive, original starts and evaluation data are held separately. We verified the archive and each XYZ digest against [lock.json](lock.json), then reproduced all twelve reported events using AndreasHad's original scorer. The [follow-up check](score_check.py) also counts the first uninterrupted run above the limit. It checks the scorer, fibre file and XYZ digests. Only the numerical measurements can be replayed this way.

With NumPy, SciPy, tifffile and OpenCV installed, run from this directory. Set `EVAL` to the trusted directory containing AndreasHad's original `contact_score.py` and `fibres12.npz`. Set `PATCHES` to the directory containing the twelve locked TIFXYZ folders.

```sh
python "$EVAL/contact_score.py" "$PATCHES" "$EVAL/fibres12.npz" --json distances.json
PYTHONPATH="$EVAL${PYTHONPATH:+:$PYTHONPATH}" python score_check.py "$PATCHES" "$EVAL/fibres12.npz" > first_runs.csv
```

In the CSV, `over` records a threshold crossing and `edge` records the last covered point if the patch ends first. `run_to_edge` is 1 if the first excursion continues to the boundary.

## What was checked

All twelve centres match their supplied XYZ exactly. Across 126,773 valid vertices and 124,005 quads, the [geometry audit](audit.py) found one connected disk per patch, no holes or inverted triangles and no missing sample in the projected central 2 mm. The closest 3D boundary to any centre is 2.715 mm away. This is a geometric check. Nothing in it establishes whether a patch follows the hidden fibre.

## Geometry and assumptions

1. Input centres are level-zero XYZ in volume 20250728140407 at 9.362 µm. The level-one voxel centre convention is `(xyz - 0.5) / 2`. Use ±3 mm axis-aligned crops, in ZYX array order.
2. Find the dominant eigenvector of a local intensity-gradient structure tensor. Use it as the normal axis. At level one, follow 384 rays in the orthogonal plane by robustly integrating a slope from pooled gradient products. Fit a common height field with a bending penalty and a fixed central position.
3. At native resolution, resample the CT in a thin stack around the evolving height field, correct the derivatives for the shear of that stack and update the fit. Keep a single continuous graph over the initial tangent plane. A highly tilted fold can violate this assumption. The fit can also continue onto the wrong sheet or interpolate through weak evidence.
4. Export original scan XYZ in float32 TIFXYZ files. The seed is at zero-based row and column 60. The nominal tangent-plane pitch is 5 voxels (46.81 µm). The 300-voxel radial limit uses Euclidean distance from the start, so the footprint can differ between patches. Keep only vertices incident on the connected central sheet of valid quads. A masked area is no claim about sheet identity.

The [review experiment](PROTOCOL.md) uses the change from radial initialization to final fit as a sensitivity indicator. A separate [OneSheet cutter](cutter139.py) check uses the kit's affine registration from the other scan at stride four. Both checks run without altering submitted geometry. We kept both checks separate from the independent reading.

## Rebuild the predictions

Use a fresh directory on Linux. We used CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, tifffile 2026.12.12, requests 2.34.2 and numcodecs 0.18.0. The evaluator's original unmodified CSV and the fixed digests in [fit.py](fit.py) identify the case set. Place the CSV outside the checkout and provide its path as `STARTS`. The raw cache requires approximately 6.4 GB. No GPU is needed.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
W=$(mktemp -d)
python synthetic.py
python test_audit.py
for level in 1 0; do
  python contact_ct.py "$STARTS" "$W/cache" --level "$level" --record "$W/ct139_l$level.json"
done
python fit.py "$STARTS" "$W" "$W/run"
python audit.py "$STARTS" "$W/run/patches" > "$W/geometry.json"
python pack.py "$STARTS" "$W/run" "$W/patches.zip"
python verify.py "$STARTS" "$W/patches.zip"
```

The file [verify.py](verify.py) also checks the supplied ZIP directly without any CT cache. The XYZ digests use interleaved XYZ, row-major uncompressed little-endian float32, including the mask. ZIP bytes can depend on the compression and TIFF implementations. Treat any mismatch as a discrepancy to investigate. The synthetic check uses smoothly curved idealized layers. It is not evidence of accuracy at real contacts.

For secondary analysis after the patch lock, use the pinned OneSheet archive. No realigned or cut mesh is returned for scoring. For the original environment, the exact SHA-256 digests of both private tables are in [lock.json](lock.json). The cutter replay on cached fields reproduced its original table. Neither table is included in the evaluator archive.

```sh
curl -fL https://github.com/praysimanjuntak/onesheet/releases/download/v0.19.0/onesheet-clean.zip -o "$W/onesheet-clean.zip"
python cutter139.py "$W/run/patches" "$W/cutter.csv" --cache "$W/fields" --kit "$W/onesheet-clean.zip"
sha256sum "$W/run/audit.csv" "$W/cutter.csv"
```

## Credits

- [AndreasHad](https://github.com/AndreasHad04/) prepared the blind contacts, supplied the scoring script and reviewed the CT strips. His [PHerc. 139 unrolling repository](https://github.com/AndreasHad04/pherc139-unrolled) documents the method, meshes and limitations. Explore the [interactive viewer](https://andreashad04.github.io/pherc139/) or see its [viewer source](https://github.com/AndreasHad04/pherc139).
- The Vesuvius Challenge team provided the [scan and hand-traced fibres](https://scrollprize.org/data).
- Pray Apostel developed [OneSheet](https://github.com/praysimanjuntak/onesheet), used here for the separate cutter check.

Derived CT geometry is subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
