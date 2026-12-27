# Check a patch boundary and try a CT-guided fill

An experimental, opt-in tool for the point where an unwrapper has isolated a small defect and can follow the same surface around its entire perimeter. The [original Ridge workflow](../) stays available unchanged.

**Reviewers** · Use the HTML sent to you and export your notes before opening the results. The [frozen protocol](PLAN.md) and [prediction receipt](receipt.json) contain no assignments. **Researchers** · See [trial outcomes and limitations](RESULTS.md) for the 96 spatially separated holdouts. Human review is pending.

## What an operator gets

1. Check the two outside rings of an 11 × 11 grid on the scan. Confirm both follow the intended sheet and face. If the damaged region reaches either ring, stop. A ring check can miss a convincing but wrong boundary.
2. Run the proposal command. It records low support, gaps on the inner ring, contrast and bending. A refusal saves reasons and any weak vertex positions in native XYZ and source grid row/column. A refusal exports no editable patch.
3. For a candidate, compare the original and suggested surface in the local CT preview. Follow the material across the joins on adjacent slices in your usual unwrapper. A path can stay on the right sheet and move onto the opposite face. If you are unsure, leave the source in place.
4. Only after review, apply the candidate to a **new** full-size surface. The tool replays the proposal and verifies the source, diagnostics, candidate and copied coordinates. It replaces all 49 interior points and preserves all other vertices. No operation writes into the source mesh.

Use a plain native TIFXYZ directory with only `x.tif`, `y.tif`, `z.tif` and `meta.json`. Sidecars and additional channels are refused. Check the scan yourself if the metadata lacks its ID. Supported scans are Paris 4 `20230205180739` and PHerc. 1667 `20251217075048`. Source XYZ always uses native level 0. The latter reads masked CT at level 2. This experiment targets grids with about 130–200 µm median spacing. CT access requires the public data hosts or a populated, matching cache.

## Try a known development location

Use Python 3.12 from `continuation/patch_fill/ct_align`. The fetch step pulls about 105 MiB of public reference meshes. CT downloads are local to the sampled regions.

```sh
python -m pip install -r ../requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
W=$(mktemp -d)
python ../fetch.py "$W"
M="$W/meshgp/20231022170901"
```

The walkthrough uses an intact public area so the two surfaces can be compared. Check the outer rings at zero-based row 41, column 871 before proceeding. Use `--replace` only if you mean to discard the entire 7 × 7 interior in the new copy. Omit it for an empty hole.

```sh
python operator_ct.py propose "$M" "$W/review" "$W/operator-cache" \
  --scan 20230205180739 --center 41 871 --checked-rim --replace
python operator_ct.py preview "$M" "$W/review" "$W/operator-cache"
```

Open `$W/review/preview.html`. The middle panel shows the difference above and bare CT below. The review folder also holds `candidate.tifxyz` and `review.json`. To try a refusal on the same development mesh, use a fresh review folder and centre 217 1300. Exit 3 signals a warning. Inspect `diagnostics` and `weak_source` in the JSON. A missing input or download error is a different failure and must be resolved before use.

After inspecting an eligible proposal and only if the repair is acceptable, run

```sh
python operator_ct.py accept "$M" "$W/review" "$W/operator-cache" "$W/new.tifxyz" --reviewed-in-ct
```

The real-mesh integration test exercises both scans, refusals, stale data, empty interiors, previews and full-size copies in temporary directories.

```sh
python check_cli.py "$W" "$W/operator-cache"
```

## Reproduce the frozen experiment

Use the setup and fetch steps above. The original maps are already pinned in the parent folder. Start with new output directories. Allow roughly 2 GiB for decoded CT in addition to meshes and temporary arrays. The processor-only test requires no GPU. BLAS, hardware or dependency changes may affect exact hashes.

```sh
python ../gp_masks.py "$W/meshgp" "$W/masks"
python ../tiles.py "$W" "$W/tiles"
python draw_new.py "$W" "$W/tiles" "$W/run"
python sparse_cache.py "$W/run" "$W/cache"
python predict_new.py "$W/run" "$W/cache" 4
cmp receipt.json "$W/run/receipt.json"
python check_run.py "$W/run" "$W/cache"
python score_new.py "$W/run" "$W/cache"
cmp scores.json "$W/run/scores.json"
python check_sparse.py "$W/run" "$W/cache"
```

The scorer writes `cases.csv` locally. Keep the individual rows away from reviewers. The sparse reader requires pinned scan metadata, the exact missing-key response and a complete listing. For the wider review images only, an empty directory also requires confirmation against its parent. Network failures do not qualify. The ordinary operator command stops on unavailable CT unless the required blocks are already verified in the cache.

## Run another masked session

The study uses a private seed committed by digest in the plan. The issued HTML has SHA-256 `5c7d2bfe96035de572c07c6605c33e749af7a1be911ca6d7395af228d802d266`. The default builder and scorer require the original study seed. A separate operator can draw a new review from the same 96 predictions using the commands below. New draws can overlap and are not new spatial holdouts.

```sh
python -c 'import secrets,sys,pathlib; pathlib.Path(sys.argv[1]).write_bytes(secrets.token_bytes(32))' "$W/other.seed"
python review_draw.py --replicate "$W/run" "$W/cache" "$W/other.seed" "$W/other"
```

Give the participant only `Boundary-Review.html`. Retain the seed, key and response privately. The reviewer first assesses the scan alone, then judges each path independently on three slices with two context slices. The two repeats check consistency and never increase the primary denominator. Use the full export for scoring.

```sh
python review_score.py --replicate "$W/run" "$W/other.seed" \
  "$W/other/Boundary-Review.html" "$W/sheet-review-v2-14-of-14.json"
```

The optional timer measures paired review activity only. The program reports aggregate ratings and repeat agreement. Obtain consent before publishing any participant results.

## Credit and use

Waleed ([@waleed2247](https://github.com/waleed2247)) with AI-assisted development and testing. Thanks to the Vesuvius Challenge contributors and annotators. Original code uses the [MIT licence](../../../LICENSE). [Data sources, acknowledgements and terms](../README.md#credit) apply to the fitted maps and CT-derived views. The public release excludes the original volumes, meshes, assignment key and individual responses.
