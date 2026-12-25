# How to check the scores

A reviewer can ignore our tables and run the standalone methods directly on the masks. Each prediction is an int32 ZYX array, with zero background. Only the evaluator needs manual skeletons. Check your own result using the upstream CLI. Then use the replay wrapper to compare digests and every scorecard field.

## Environment

Use Python 3.12 on x86-64 Linux for the closest match. Run commands from this repository root. Use a fresh output path for every example.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
git clone https://github.com/jonmarrs/scrollgt.git ../scrollgt
export GT="$(cd ../scrollgt && pwd)"
git -C "$GT" checkout --detach cd496a298e277aeabfc3ede83304f8df869ecc76
python -m pip install -r requirements.txt "$GT" scikit-learn==1.8.0 pillow==13.0.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(cd portable && python -B -m unittest -q)
(cd review && python -B -m unittest -q)
```

The predictor alone needs only NumPy and SciPy. The local reference environment used CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Linux x86-64, AMD EPYC 9V74 and NumPy’s SkylakeX OpenBLAS kernel. Adjust the checkout destination if that path is already in use. Keep line endings as LF. Use a trusted checkout. The upstream target loader permits pickled skeleton data.

## One external check

```sh
cube=s3_00994_01994_00494_512
target="$GT/data/fibers_$cube"
work=$(mktemp -d)
cp "$target/mask.npz" "$work/input.npz"

python portable/repair.py "$work/input.npz" "$work/repair"
scrollgt score-fibers "$work/repair/labels.npy" "$target" --json-out "$work/repair.json"

python portable/ridge2/trace_v2.py "$work/input.npz" "$work/ridge"
scrollgt score-fibers "$work/ridge/labels.npy" "$target" --json-out "$work/ridge.json"

python - "$cube" "$work" <<'PY'
from pathlib import Path
import json, sys
cube, work = sys.argv[1:]
for mode in ("ridge", "repair"):
    ref = Path("scores") / mode / f"fibers_{cube}.json"
    got = Path(work) / f"{mode}.json"
    if json.loads(ref.read_text()) != json.loads(got.read_text()):
        raise SystemExit(f"Difference for {mode}. Please report both cards.")
    print(mode, "full card agrees")
PY
```

To check a failure case use `s5_13497_01497_02497_256`. The low-level Ridge script can overwrite arrays in an existing directory. The [front end](trace_mask.py) uses a fresh directory and validates output.

## Complete replay

```sh
python reproduce.py "$GT" outputs/repair --mode repair
python reproduce.py "$GT" outputs/ridge --mode ridge
python reproduce.py "$GT" outputs/archive --mode archive
python reproduce.py "$GT" outputs/one s5_13497_01497_02497_256 --mode ridge --review --keep
python summary.py > "$work/results.md"
diff -u RESULTS.md "$work/results.md"
```

Omit cube names to run all 21 sequentially. The wrapper expects source files at the pinned revision, checks SHA-256 digests, runs a predictor on a copied mask with a generic filename, verifies the positive foreground and flag array, then starts the upstream CLI in a separate process. It records actual JSON scorecards and a report, and exits nonzero for differences. The predictor is a separate process, without an OS sandbox. If the environment differs, include the actual cards, digests, versions and CPU dispatch information with your report.

For a CPU dispatch sensitivity test, see the commands in [dispatch.json](dispatch.json). One redundant local Repair scoring job on s3_03494_01494_00494_512 found the same scores before its temporary cleanup collided with the other job. Both had scored the same prediction. The retained foreground cache reconstructed the full label digest on all eleven 512³ targets. One Ridge scoring worker was restarted from the saved prediction after memory pressure. No rule or threshold was changed.

The manifest stores the complete `labels.npy` digest and the digest of the C-order packed flag bytes inside the NPZ. The latter ignores ZIP metadata. The optional `--review` recomputes the supplementary comparison for Ridge v2.1. To check the [repair controls](REPAIR.md), use `--keep` and apply `ablate.py` to the saved run and `card.json`. Permit several GiB of RAM. One temporary 512³ output occupies 512 MiB plus flags. With `--keep`, allow at least 6.2 GiB per complete method. [Shared CPU measurements](scores/resources.csv) include predictor startup and file writes. They exclude scoring. Large targets may take minutes each.

## What the evidence represents

- [ScrollGT](https://github.com/jonmarrs/scrollgt/tree/cd496a298e277aeabfc3ede83304f8df869ecc76) 0.9.2, scoring version 3, tolerance two voxels. The frozen and stable full passes called the pinned `score_fiber_prediction` function with the three original scoring modules. Repair used the upstream Python CLI. Component floors are from the targets’ published metadata. The ablation diagnostic separately recomputes the component metrics it uses.
- [Loomline](https://github.com/a88132100/papyrus-loomline/tree/9a518a54b516c4d4e68ae9576ea5728948606b39/scores/exact) comparison values come from the 21 published scorecards. We checked the card files at the pinned commit. We did not rerun that predictor. The manifest includes their hashes so a reviewer can check the comparison independently. [Prior verification](https://github.com/jonmarrs/scrollgt/issues/19) belongs to Loomline.
- [Original mask model](https://huggingface.co/scrollprize/fiber_hz_vt) and Villa Dataset004 annotations are distributed separately through ScrollGT. Their respective licenses and terms apply. No benchmark arrays, annotation files, source CT volumes or third-party implementations are redistributed here.
- v2.1 and Repair were created after the archived v2 results were known. Development involved annotated data. No privately withheld benchmark data or upstream endorsement is claimed. The MIT license covers the original software and documentation.
