"""Trace copied masks, score with the pinned ScrollGT CLI, then check full cards."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parent
ENTRY = {"ridge": "portable/ridge2/trace_v2.py", "archive": "ridge2/trace_v2.py",
         "repair": "portable/repair.py"}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(path, expected):
    if digest(path) != expected:
        raise ValueError(f"SHA-256 mismatch for {path}")


def unpack(path, shape):
    n = int(np.prod(shape))
    with np.load(path, allow_pickle=False) as u:
        b = u["packed"]
        if (tuple(u["shape"]) != shape or b.dtype != np.uint8
                or b.shape != ((n+7)//8,)):
            raise ValueError(f"bad mask format in {path}")
    return np.unpackbits(b, count=n).reshape(shape).view(bool), hashlib.sha256(b).hexdigest()


def inspect_output(run, mask_file, side, mode):
    shape = (side,)*3
    labels = np.load(run/"labels.npy", mmap_mode="r", allow_pickle=False)
    if labels.dtype != np.int32 or labels.shape != shape:
        raise ValueError("bad label dtype or shape")
    kind = "added" if mode == "repair" else "unresolved"
    mask, _ = unpack(mask_file, shape)
    extra, fingerprint = unpack(run/(kind+".npz"), shape)
    for i, plane in enumerate(labels):
        if (plane < 0).any():
            raise ValueError("negative labels")
        if mode == "repair":
            if (extra[i] & mask[i]).any() or not np.array_equal(plane > 0, mask[i] | extra[i]):
                raise ValueError("bridge provenance failure")
        elif (extra[i] & ~mask[i]).any() or not np.array_equal(plane > 0, mask[i]):
            raise ValueError("foreground or uncertainty mismatch")
    return {"labels_sha256": digest(run/"labels.npy"), "packed_sha256": fingerprint,
            kind: int(extra.sum())}


def reproduce(gt, out, mode, cube, info, keep, review):
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    env.pop("PYTHONPATH", None)
    dest = out/mode/cube
    dest.mkdir(parents=True)
    target = gt/"data"/("fibers_"+cube)
    expected = info["outputs"][mode]
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        # Give the predictor just one copied mask under a generic name.
        path = Path(tmp)
        mask = path/"mask.npz"
        shutil.copyfile(target/"mask.npz", mask)
        verify(mask, info["inputs"]["mask.npz"])
        run = dest/"run" if keep else path/"run"
        subprocess.run([sys.executable, "-B", str(ROOT/ENTRY[mode]), str(mask), str(run)],
                       check=True, env=env, cwd=path)
        got = inspect_output(run, mask, info["side"], mode)
        (dest/"hashes.json").write_text(json.dumps(got, indent=2)+"\n")
        for file, sha in info["inputs"].items():
            verify(target/file, sha)
        env["PYTHONPATH"] = str(gt/"src")
        card = dest/"card.json"
        with (dest/"scrollgt.log").open("w") as log:
            subprocess.run([sys.executable, "-B", "-P", "-m", "scrollgt.cli", "score-fibers",
                            str(run/"labels.npy"), str(target), "--json-out", str(card)],
                           check=True, stdout=log, cwd=path, env=env)
        actual = json.loads(card.read_text())
        reference = json.loads((ROOT/"scores"/mode/("fibers_"+cube+".json")).read_text())
        if review:
            result = subprocess.check_output([sys.executable, "-B", str(ROOT/"review/evaluate.py"),
                                              str(target), str(run)], env=env, cwd=path)
            (dest/"review.json").write_bytes(result)
            if json.loads(result) != json.loads((ROOT/"scores/review.json").read_text())[cube]:
                raise ValueError("seed evaluation mismatch")
        return dict(cube=cube, mode=mode, exact_card=actual == reference,
                    exact_output=got == expected, erl=actual["metrics"]["erl"],
                    erl_merge_penalized=actual["metrics"]["erl_merge_penalized"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gt", type=Path, help="ScrollGT checkout")
    p.add_argument("out", type=Path, help="new output directory")
    p.add_argument("cubes", nargs="*", help="bare cube names, default all 21")
    p.add_argument("--mode", choices=ENTRY, default="ridge")
    p.add_argument("--keep", action="store_true", help="keep volumes (about 6.2 GiB in total)")
    p.add_argument("--review", action="store_true", help="also check v2.1 NML and seed analysis")
    a = p.parse_args()
    if a.review and a.mode != "ridge":
        p.error("--review requires --mode ridge")
    index = json.loads((ROOT/"manifest.json").read_text())
    cubes = a.cubes or sorted(index["cubes"])
    if len(set(cubes)) != len(cubes) or set(cubes) - index["cubes"].keys():
        p.error("duplicate or unknown cube")
    gt, out = a.gt.resolve(), a.out.resolve()
    for rel, sha in index["scorer"].items():
        verify(gt/rel, sha)
    for rel, sha in index["predictors"].items():
        verify(ROOT/rel, sha)
    out.mkdir(parents=True)
    results = []
    for cube in cubes:
        row = reproduce(gt, out, a.mode, cube, index["cubes"][cube], a.keep, a.review)
        print(json.dumps(row), flush=True)
        results.append(row)
        (out/"report.json").write_text(json.dumps(results, indent=2)+"\n")
    if not all(r["exact_output"] and r["exact_card"] for r in results):
        raise SystemExit("Differences found. Inspect report.json, card.json and hashes.json.")


if __name__ == "__main__":
    main()
