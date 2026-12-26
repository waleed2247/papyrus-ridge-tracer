# Replay the registered experiments from public data

You can reconstruct the selected paths, fit the surfaces and check the scores without a private message, login, GPU or access to AndreasHad's original contact pack. This route is for the two registered cohorts only.

## Quick start

Use 64-bit Linux, Python 3.12, Bash and curl. Run from this folder in a fresh checkout. The output directory holds the downloads, reconstructed annotations, grids and results. The first command sequence checks the lighter input stage. It downloads a pinned 1.26 GB SQLite snapshot and smaller public files.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
W=$(mktemp -d)
bash replay.sh "$W" inputs
```

Run one or both comparisons. Budget roughly 10 GiB of CT traffic per cohort, in addition to the annotation snapshot. CT is streamed through memory. The script verifies every per-case CT manifest and XYZ digest before reporting the new scores. Use a fresh output directory for a new experiment.

```sh
bash replay.sh "$W" first
bash replay.sh "$W" second
```

Alternatively, use `bash replay.sh "$W" both` once. Results are `first.csv` and `second.csv`. Each row records the walk length, stop reason and 2 mm flag per arm. Inspect `base` and `recovered` under either cohort folder in VC3D. The assisted outputs are in `$W/guided`. Set scale from each mesh's metadata. Positions are full-resolution XYZ, volume 20250728140407.

## What is checked

1. [public_walks.py](public_walks.py) reads the public PHerc. 139 v22 main database and the official r2 transform, reproduces candidate walks at public unrolling disagreements and matches their full float64 content against [40 digests](walk_hashes.json). No original test coordinates are bundled. Both the ordered walk hashes and seed CSVs must match the pre-fit receipts, as must the second cohort's single-point CSV. Rebuilding the original exclusion process itself still requires the twelve development seeds. See the [original protocol](PLAN.md) and [registered amendment](REGISTRATION.md).
2. [stream.py](stream.py) passes just the seeds and raw CT to the fitted arms. [guide.py](guide.py) uses the two resulting grids and one additional rounded XYZ point. Access to that point makes this an assisted comparison. Do not use score files to select a correction.
3. [public_score.py](public_score.py) is a second implementation of AndreasHad's distance endpoint for these connected grids. It reconstructs bilinear sampling with 32 subpixel increments, checks mask boundaries, and walks at one voxel of arclength until the first sample strictly above 4.5 voxels. The original scorer provided by AndreasHad remains the comparison standard. This replica rejects a hole in a patch. A plus or a walk end indicates a lower bound.
4. Exact results may depend on the numerical stack. Investigate a mismatch rather than bypassing the recorded hashes. If the hosted store has changed, provide the matching unmodified v22 snapshot as `$W/labels.vcobj` before running. The script fails on a different size, server ETag or file digest. A changed public snapshot could prevent replay. Keep the original in your own local cache.

## Reproduction check

We rebuilt both sets of walks from the pinned public inputs and checked all 100 surface outputs against their locks. With the cached grids, the public scorer reproduced the distance and stop reason of the original scorer on every output. The replay checks used cached downloads and grids. A first run on a new machine depends on the listed public sources remaining available.

## Credits and scope

CT and fibre annotations come from the [Vesuvius Challenge](https://scrollprize.org/data) under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). [Abd Elilah Tauil](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair) supplied the disagreement catalogue comparing spiral-fit-repair with [AndreasHad's VOLUTA](https://github.com/AndreasHad04/pherc139-unrolled). The catalogue locates disagreements. It supplies no verified winner. [AndreasHad](https://github.com/AndreasHad04/) designed the original contact test and provided its scoring method. He deliberately chose his twelve development contacts where his own VOLUTA turns lost a fibre. The new samples were selected separately.
