"""Export Ridge labels and the method-specific flag as a local Zarr v2 group."""
import argparse
import itertools
import json
from pathlib import Path
import tempfile
import zlib

import numpy as np

from ridge.trace import load_mask


def write_array(folder, a, dtype, attrs):
    shape = tuple(map(int, a.shape))
    chunk = (64, 64, 64)
    folder.mkdir()
    layout = dict(zarr_format=2, shape=shape, chunks=chunk, dtype=dtype,
                  compressor={"id": "zlib", "level": 3}, order="C",
                  fill_value=0, filters=None, dimension_separator=".")
    (folder/".zarray").write_text(json.dumps(layout, indent=2))
    (folder/".zattrs").write_text(json.dumps(attrs, indent=2))
    for pos in itertools.product(*(range(0, d, c) for d, c in zip(shape, chunk))):
        view = a[tuple(slice(p, p+c) for p, c in zip(pos, chunk))]
        if not view.any():
            continue
        block = np.zeros(chunk, dtype=dtype)
        block[tuple(slice(0, d) for d in view.shape)] = view
        key = ".".join(str(p//c) for p, c in zip(pos, chunk))
        (folder/key).write_bytes(zlib.compress(block.tobytes(), 3))


def export(prediction, out, origin, spacing):
    if out.exists():
        raise FileExistsError(out)
    if len(origin) != 3 or not np.isfinite(spacing) or spacing <= 0:
        raise ValueError("provide three origin indices and a positive voxel size")
    labels = np.load(prediction/"labels.npy", mmap_mode="r", allow_pickle=False)
    keys = [k for k in ("unresolved", "added") if (prediction/(k+".npz")).is_file()]
    if len(keys) != 1:
        raise ValueError("expected one of unresolved.npz and added.npz")
    flags = load_mask(prediction/(keys[0]+".npz"))
    if (labels.dtype != np.int32 or labels.shape != flags.shape
            or np.min(labels) < 0 or np.any(labels[flags] == 0)):
        raise ValueError("expected nonnegative int32 labels and foreground flags")
    attrs = {"_ARRAY_DIMENSIONS": ["z", "y", "x"], "origin_zyx": list(origin),
             "voxel_size_um": spacing}
    with tempfile.TemporaryDirectory(dir=out.parent) as root:
        z = Path(root)/"traces"
        z.mkdir()
        (z/".zgroup").write_text('{"zarr_format":2}')
        (z/".zattrs").write_text(json.dumps(attrs, indent=2))
        write_array(z/"labels", labels, "<i4", attrs)
        write_array(z/keys[0], flags, "|u1", attrs)
        if out.exists():
            raise FileExistsError(out)
        z.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prediction", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--origin", type=int, required=True, nargs=3, metavar=("Z", "Y", "X"))
    p.add_argument("--voxel-um", type=float, required=True)
    a = p.parse_args()
    export(a.prediction, a.out, a.origin, a.voxel_um)
