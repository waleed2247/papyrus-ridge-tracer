# What changes when a fiber guides a narrow strip?

**Real CT, short extensions, uncertain sheet identity.** We fit a 49 × 9 strip, starting in the direction of a proposed fiber. We used the same CT and the same start for all methods within a trial. With a CT-estimated starting plane and the first 50 ranked whole-path suggestions per cube, adding fractional fiber offsets changed **30 suspected jumps to 19 across 174 eligible directions** from Scrolls 3 and 5. It averted 19 while introducing eight. Integer offsets also gave 19. The two methods agreed in count, without evidence of an advantage from fractional refinement. The larger [224 × 224 patch experiment](PATCHES.md) tests a separate propagation algorithm.

[Measurements by cube and control](MEASUREMENTS.md) · [Paired trial data](trials.csv) · [Reversal examples](STRIP_FIGURE.md) · [Try the surface exporter](EXTEND.md) · [Synthetic stress test](../SHEETS.md)

![One corrected jump and one induced jump in the same Scroll 5 cube, using a mesh start.](strip_figure.png)

## Findings that constrain the claim

- In the original mesh-start comparison, the 231 eligible CT-ranked directions had 33 suspected jumps with unassisted CT, 24 with refined paths and **11 with a simple straight prior**. The supplied triangle normal may favor straight extrapolation. The figure shows deliberately selected extremes of this first experiment.
- We next estimated both position and orientation without a mesh. Of the 174 eligible CT-ranked directions, Scroll 3 accounted for 150 and improved from 23 jumps to 13. Scroll 5 accounted for 24 and moved from seven to six, with five removed and four introduced. The straight prior gave 30 across both scrolls. Mean absolute depth error fell from 6.39 to 5.45 voxels with refined paths. Omitting the two [flagged Scroll 3 cubes](TRANSFER.md) gives 23 → 14 jumps among 136 directions. The eligible populations differ by start. Compare within each row.
- The original question also concerns *which* fibers we prioritize. For a common set of tasks, intervene only on seeds in a given top-50 queue. On 454 mesh-start tasks the unassisted, geometry, mask and CT-ranked policies had 66, 52, 60 and 57 jumps. On 358 CT-start tasks they had 65, 53, 49 and 54. There was **no consistent win for the CT ranker**. At ten CT-ranked paths per cube the net gain was one jump with mesh starts and zero with CT starts.
- A separate CT-start test using the [short-window scan](../review/WINDOWS.md) gave 29 → 31 jumps on 211 eligible directions. The exploratory halfway blend gave 19 here, 17 in the previous whole-path set and eight vs seven unassisted on the Scroll 5 whole-path subset. We have no grounds to select a universal default from these comparisons.
- A review flag marks at least eight consecutive positions with a spread of at least eight voxels among the CT-only, straight and refined fits. It marked **104/174** CT-start directions, including all eight newly introduced jumps. The 70 unflagged directions still contained five suspected jumps. The same check missed one newly introduced jump with mesh starts. It is a warning, never a certificate.
- The [Scroll 1 spiral](SCROLL1.md) is a secondary check. It includes development cubes. On whole paths the two starts gave 18 → 19 and 18 → 15 respectively. The measurements include all five cubes.

## Run without a reference

Use [the local whole-path command](../review/PRIORITY.md#use-a-new-cube) or [the short-window command](../review/LOCAL_WINDOWS.md) to produce a centers file. Use the exact same aligned CT file. For a public queue made by the benchmark exporter, supply the matching verified TIFF instead. A fresh output directory is required.

```sh
python strips/local.py ../my-queue/centers.json ct.npy ../ribbons
python strips/test_strips.py -q
```

The index records both directions, refusals and disagreements. Each accepted NPZ has a mode axis followed by 49 along-strip and nine transverse positions. `flat` contains trilinearly sampled CT values. `coords_zyx` adds a last axis for local voxel coordinates. Add `origin_zyx` once for full-scroll coordinates. The program checks frame metadata, CT bytes and integer consistency. It cannot confirm the original physical registration.

## Task definition and controls

Use the union of the three archived [v2.2 queues](../scores/profiles.json), in each direction, with no retries. The study starts from a fiber's first point and its first 12 voxels of heading. “CT alone” omits all subsequent fiber guidance. It shares this initialization. The original study projects the point onto the interior of the nearest reference triangle within six voxels and uses its normal. Reject near-ties with another ID within two voxels of that distance. The follow-up starts at the unprojected point. It estimates the dominant normal in a centered 25³ CT block from gradients at σ = 1.5 with Gaussian weights at σ = 5. It fits before inspecting the mesh. Project the heading onto the starting tangent plane, rejecting an absolute dot product with the normal above 0.65.

Extend 48 steps, about 0.38 mm in the starting plane, across a nine-voxel ruling. At each row, search integer normal depths −32 through 32, with a fixed start and a free far end. Average transverse intensities and compare an 11-sample depth profile to the initial profile by one minus normalized correlation. A dynamic program permits steps of at most two voxels, charging 0.12 times absolute step plus 0.15 times squared step. Reject out-of-frame, unreachable or contrast-free starts.

Each cue supplies a relative normal displacement from its own first point. Interpolate only the first forward-moving portion, within six transverse voxels and the depth range. Add 0.6 times squared depth residual divided by 36, capped at 0.6. Compare original integer paths, [fractionally refined paths](../review/CENTERS.md), half and double weight, zero displacement and sign-reversed displacement. The straight and reflected controls retain the integer support mask. The CT-start follow-ups also use zero displacement everywhere and a half-displacement blend with zero outside refined support. These latter two apply the full weight throughout.

The scoring mesh must identify the same target across all 49 center rays with no fold ambiguity above 0.05 voxel, initial depth within 0.05 of zero for a mesh start or six for a CT start, absolute depth at most 32 and consecutive difference at most two. Other IDs are intersected within ±42 voxels. Require a nearest competitor 10–36 voxels from the target at the start and at least 40 rows. A suspected jump requires **eight consecutive assessable rows** where a competitor is within seven voxels of the prediction and at least two closer than the target. Competitors may change during a run. A far miss can escape this rule, so we also report mean absolute target error across all 49 rows.

The whole-path queues yield 2,102 attempted directions from Scrolls 3 and 5 per initialization. Only 454 and 358 met the respective geometry and tracking requirements. The short-window set has different seeds and starts, with 211 of 1,182 directions eligible. The two smaller held-out Scroll 5 cubes contributed **no assessable trials**. The test needs separable surfaces and cannot resolve exact sheet contacts. Trials overlap, may reuse seeds and are clustered within cubes. No significance test treats them as independent. These are exploratory local comparisons on known public data. The original plan preceded inspection of strip outcomes. CT starts, short paths, the disagreement test and sensitivity checks followed that inspection.

## Rebuild all references and trials

Follow the [pinned setup](../REPRODUCE.md). Set `GT` to the full ScrollGT checkout. Use an empty work directory and keep the large source files outside this repository. The [Scroll 5 reference](../S5_SHEETS.md) uses 44 numbered segment grids. The [Scroll 3 extractor](scroll3.py) reads the SHA-pinned [Thaumato OBJ](https://dl.ash2txt.org/full-scrolls/Scroll3/PHerc332.volpkg/paths/20240702133100_thaumato_20231117143551/mesh_flatboi.obj) in absolute XYZ. Keep triangles within a 40-voxel margin with edge lengths 0.1–96 and cross product norm above one. Assign local components by vertex connectivity. A crop or mesh gap can split a physical winding. Some triangles span much of a strip. Local component numbers and segment tags are geometric proxies, without independent certification.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$GT/src"
work=$(mktemp -d)
CT="$work/ct"
MESH="$work/tri"
NML="$work/seed"
mkdir "$NML"
python fetch_ct.py --out "$CT" --all
python fetch_sheets.py --cache "$work/s5" --out "$MESH" --all --audit-all
python strips/scroll3.py "$work/thaumato.obj" "$MESH"
python strips/scroll1.py "$work/s1" "$MESH"
for path in "$MESH"/*.npz; do
    cube=$(basename "$path" .npz)
    target="$GT/data/fibers_$cube"
    python portable/ridge2/trace_v2.py "$target/mask.npz" "$work/run-$cube"
    python review/to_nml.py "$target" "$work/run-$cube" "$NML/$cube.nml" --dataset local-frame-check
done
python strips/experiment.py "$GT" "$CT" "$MESH" "$work/mesh" --nml-dir "$NML" --save-strips
python strips/experiment.py "$GT" "$CT" "$MESH" "$work/auto" --nml-dir "$NML" --save-strips --ct-start
python strips/window_trial.py "$GT" "$CT" "$NML" "$MESH" "$work/windows"
python strips/report.py "$work/mesh" "$work/auto" "$work/windows" "$work/report"
for file in inputs.csv trials.csv policies.csv MEASUREMENTS.md; do
    cmp "strips/$file" "$work/report/$file"
done
```

[Inputs](inputs.csv) gives counts and digests, [trials](trials.csv) includes per-mode run lengths, wrong-row counts and errors, and [policies](policies.csv) pools results. A run of eight or more is a jump. Blank means the arm was unavailable. Exact digests depend on the numerical environment. The report recomputes whole-path metrics from saved fits. Keep intermediate CT, mesh and unfolded arrays under the [source data terms](../CT_DATA.md).
