# PHerc0139 extension benchmark

We compare the full **28 extension cases** in Mihajlo Nestorović’s [80-case benchmark](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/SUPPLEMENTARY.md). This family starts from an approved strip along one edge. It covers 11 locations on four windings with extensions 1.9–15.2 mm deep. Several trials reuse each location. The other 52 cases test holes and different context layouts.

The [upstream tables](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/docs/results) contain per-case scores. No GrowPatch or SurfNet output meshes were needed or regenerated. For these 28 extensions, GrowPatch alone averaged 81.82 with 7 failures. GrowPatch followed by SurfNet averaged 82.70 with 6 failures. The often-quoted 87.47 and 9 failures refer to all 80 cases.

## Rebuild and check the cases

Run from the directory containing these scripts. Use a fresh working directory outside the repository. The tested environment is Linux x86-64 with Python 3.12 and CPU PyTorch. No GPU, model weights, VC3D or CT volume are required for case generation and scoring.

```sh
WORK=$(mktemp -d)
UP="$WORK/RectoLocalScrollSolvers"
CASES="$WORK/cases"
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git "$UP"
git -C "$UP" checkout --detach 54435f432b755469c4214105037507f667dd18f9
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.10.0+cpu
python -m pip install numpy==2.3.5 scipy==1.17.0 PyYAML==6.0.3 tifffile==2026.9.20 Pillow==13.0.0
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python generate_cases.py "$UP" "$WORK/mesh" "$CASES"
python generate_cases.py "$UP" "$WORK/mesh" "$CASES" --verify-only
python verify_examples.py "$UP" "$CASES"
```

The builder downloads four registered TIFXYZ grids from the Vesuvius Challenge open-data bucket. It checks the upstream modules, configs, example data, score tables and mesh files against [local SHA-256 pins](benchmark_pins.json). To replay from the cache use a fresh case directory and add `--offline`.

We call the upstream grid resampling, normal, placement and layout functions. Both config files are replayed in the original random order, including the discarded draft perturbations. The builder emits only the 80 selected windows and takes each winding spacing from the published case record. It omits the optional thin-plate and draft predictions. We check case origins, extents, layouts, counts and hashes of float32 XYZ and boolean masks. Normals are regenerated in PyTorch and may differ slightly across CPUs. For both supplied examples we check XYZ and masks exactly and normals within 0.0000001. The example test exports approved-only inputs and replays the supplied thin-plate predictions through the same CPU evaluator. Both rounded scores and wrong-sheet fractions matched on the tested machine.

## Hand one case to a reviewer

```sh
NAME=0139_w056__04_extend_side_k40_s40__L1
python export_case.py "$UP" "$CASES" "$NAME" "$WORK/reviewer"
```

The reviewer receives `sheet.tifxyz`, `known.png` and `area.png`. The exporter calls the upstream input writer, then checks each mask and all coordinates. Every XYZ triple outside the approved mask is −1. The sheet uses level-zero XYZ voxels of [PHerc0139 scan 20250728140407](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/0/.zarray) at 9.362 µm, with 47.46 µm grid cells.

**Keep withheld coordinates out of the solver.** They contain the full reference geometry and normals. In a direct array loader pass only `np.where(K[..., None], P, -1)`, the approved mask `K` and solve mask `S`. The scored surface may also use the public scan. The upstream GrowPatch comparator uses additional precomputed segmentation and normal grids.

## Score predictions

Place one `<case-name>.npz` per trial in `PRED`. Each file should contain `Q`, a floating-point XYZ grid shaped like the input sheet, and `VQ`, its boolean validity mask. Keep all approved positions fixed. Mark missing target points invalid. Valid points must lie in the union of approved and target masks.

```sh
python score80.py "$UP" "$CASES" "$PRED" "$WORK/scores" --require-extensions --jobs 2
```

Omit `--require-extensions` to score a subset. Use `--require-all` for all 80. The script checks input hashes before reusing its per-case cache. Choose a fresh output directory if predictions change. The default single worker and `--chunk 512` limit memory. Large windows require many pairwise distance calculations.

The script runs the unmodified [upstream triangle evaluator](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/surfnet/eval/score_gpu.py) on CPU for all approved and target cells. It uses the upstream summary on every target cell. The `max_points=1` setting reduces work only for the reverse-distance diagnostic, which is discarded. Credit is full through two voxels of normal displacement, falling linearly to zero at half the winding spacing. A lateral miss over three voxels is uncovered. Uncovered positions and errors at least half a winding count as wrong. As in the upstream report, over 10% wrong after rounding the fraction to four decimals means a failed case.

The output `pairs.csv` matches each new result to the published values by exact case name. The `summary.md` report gives equal weight to each matched case and counts failures, wins, ties, losses and changes in failure status. Upstream identifiers are G (GrowPatch), GF4CmedK (GrowPatch → SurfNet, fast mode with draft retention), S5 (SurfNet), E (thin plate), RF (recto local solver) and RFS (recto local solver with its fiber step).

## Attribution

Credit Mihajlo Nestorović for [RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9), its MIT-licensed implementation and published comparisons. The registered meshes and scans are Vesuvius Challenge open data, G. Angelotti et al., [*Vesuvius Challenge – CT Scans of Herculaneum Papyri*](https://scrollprize.org/data#how-to-cite). The locally generated cases resample and mask that geometry. Preserve attribution and [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) terms when sharing derived data.
