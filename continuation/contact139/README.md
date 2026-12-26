# Twelve blind PHerc. 139 contact patches

**External assessment pending.** One CT surface per supplied start. No hand continuations, public turns, pretrained surface predictions or reference meshes enter the fitting algorithm. Each start was described as being on the flatter side of a difficult contact. There is no supplied patch or direction. The fitted disk covers all tangent directions. This is a single-point fitting experiment, separate from the earlier extension benchmarks.

[Plan before fitting](https://github.com/waleed2247/papyrus-ridge-tracer/blob/14805bdffb0bb3b5f08ebe7b2a409b7d06a68822/continuation/contact139/PROTOCOL.md) · [Locked solver before running](https://github.com/waleed2247/papyrus-ridge-tracer/tree/f178dcc9d5c89388af2f132dbce4fec828dd71b6/continuation/contact139) · [Archive and per-patch commitments](lock.json)

The evaluator has the original twelve starts. We publish the code and digests here and keep the handoff and case-level warnings separate. The blank worksheet in the handoff is optional. The main question is how many hand-traced fibres stay on the submitted sheet through 2 mm. Benchmarks on public meshes cannot answer that question.

## What was checked

All twelve centres match their supplied XYZ exactly. Across 126,773 valid vertices and 124,005 quads, the [geometry audit](audit.py) found one connected disk per patch, no holes or inverted triangles and no missing sample in the projected central 2 mm. The closest 3D boundary to any centre is 2.715 mm away. This is a geometric check. Nothing in it establishes whether a patch follows the hidden fibre.

## Geometry and assumptions

1. Input centres are level-zero XYZ in volume 20250728140407 at 9.362 µm. The level-one voxel centre convention is `(xyz - 0.5) / 2`. Use ±3 mm axis-aligned crops, in ZYX array order.
2. Find the dominant eigenvector of a local intensity-gradient structure tensor. Use it as the normal axis. At level one, follow 384 rays in the orthogonal plane by robustly integrating a slope from pooled gradient products. Fit a common height field with a bending penalty and a fixed central position.
3. At native resolution, resample the CT in a thin stack around the evolving height field, correct the derivatives for the shear of that stack and update the fit. Keep a single continuous graph over the initial tangent plane. A highly tilted fold can violate this assumption. The fit can also continue onto the wrong sheet or interpolate through weak evidence.
4. Export original scan XYZ in float32 TIFXYZ files. The seed is at zero-based row and column 60. The nominal tangent-plane pitch is 5 voxels (46.81 µm). The 300-voxel radial limit uses Euclidean distance from the start, so the footprint can differ between patches. Keep only vertices incident on the connected central sheet of valid quads. A masked area is no claim about sheet identity.

The [review experiment](PROTOCOL.md) uses the change from radial initialization to final fit as a sensitivity indicator. A separate [OneSheet cutter](cutter139.py) check uses the kit's affine registration from the other scan at stride four. Both checks run without altering submitted geometry. Predictions and outcomes must stay separate until the independent reading.

## Replay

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

Thanks to the independent evaluator for preparing the blind contacts, the Vesuvius Challenge teams for the [open CT data](https://scrollprize.org/data), and Pray Apostel for [OneSheet](https://github.com/praysimanjuntak/onesheet). Derived CT geometry is subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
