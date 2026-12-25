"""Label a packed ScrollGT mask in a fresh directory. No annotations required."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from reproduce import ENTRY, ROOT, inspect_output
import numpy as np


def trace(source, out, mode):
    if out.exists():
        raise FileExistsError(out)
    with np.load(source, allow_pickle=False) as m:
        shape = m["shape"]
        if (shape.shape != (3,) or shape.dtype.kind not in "ui" or min(shape) < 1
                or max(shape) > 512 or len(set(shape)) != 1):
            raise ValueError("expected a cubic 3D mask up to 512 voxels per side")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as t:
        run = Path(t)/"prediction"
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
        env.pop("PYTHONPATH", None)
        subprocess.run([sys.executable, "-B", str(ROOT/ENTRY[mode]),
                        str(source.resolve()), str(run.resolve())], check=True, env=env)
        result = inspect_output(run, source, int(shape[0]), mode)
        if out.exists():
            raise FileExistsError(out)
        run.rename(out)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--mode", choices=["ridge", "repair"], default="ridge")
    print(trace(**vars(p.parse_args())))
