"""Sparse sampling of the registered PHerc. 139 fiber field."""
from functools import lru_cache
import hashlib
import itertools
import json
import os
from pathlib import Path
import sys

import numpy as np
from numcodecs import Blosc

HERE = Path(__file__).resolve().parent
SHAPE = np.array([3314, 3314, 9620])
PINS = HERE / "chunk_pins.json"


def read_chunk(cache, hashes, x, y, z):
    key = f"{z}_{y}_{x}"
    if key not in hashes:
        raise ValueError(f"Chunk outside verified footprint {key}")
    data = (cache / "presence" / key).read_bytes()
    if hashlib.sha256(data).hexdigest() != hashes[key]:
        raise ValueError(f"Unexpected bytes for {key}")
    if not data:
        return np.zeros((64, 64, 64), "u1")
    return np.frombuffer(Blosc().decode(data), "u1").reshape(64, 64, 64)


class Field:
    """Input coordinates are XYZ, including global coordinates on the native fiber grid."""

    def __init__(self, cache):
        self.cache = Path(cache).resolve()
        os.environ["FIBER_CACHE"] = str(self.cache)
        sys.path.insert(0, str(HERE.parent))
        try:
            import reg
        finally:
            sys.path.pop(0)
        if reg.CACHE != self.cache:
            raise ValueError("Use one verified registration cache per process")
        self.reg = reg
        self.hashes = json.loads(PINS.read_text())
        root, pins = self.cache, self.hashes
        self._get = lru_cache(maxsize=384)(lambda x,y,z: read_chunk(root, pins, x, y, z))

    def to_field(self, xyz, offset=0):
        return (self.reg.apply(xyz, True) - offset) / 8

    def to_scan(self, points, offset=0):
        return self.reg.apply(np.asarray(points) * 8 + offset)

    def crop(self, lo, hi):
        """Return a native uint8 ZYX array covering field XYZ [lo, hi), origin lo."""
        a, b = np.asarray(lo), np.asarray(hi)
        if (a.shape != (3,) or b.shape != (3,) or a.dtype.kind not in "iu"
                or b.dtype.kind not in "iu" or (a < 0).any() or (a >= b).any()
                or (b > SHAPE).any()):
            raise ValueError("Invalid field crop")
        a, b = a.astype(int), b.astype(int)
        arr = np.empty(tuple((b-a)[::-1]), "u1")
        for k in itertools.product(*(range(i//64, (j-1)//64+1) for i,j in zip(a,b))):
            base = 64*np.array(k)
            start = np.maximum(a, base)
            end = np.minimum(b, base+64)
            def slices(origin):
                return tuple(map(slice, (start-origin)[::-1], (end-origin)[::-1]))
            arr[slices(a)] = self._get(*k)[slices(base)]
        return arr

    def sample(self, xyz, offset=0):
        """Sample scan coordinates expressed in level-zero voxels of 20250728140407."""
        return self.sample_field(self.to_field(xyz, offset))

    def sample_field(self, points):
        """Interpolate absolute level-three field coordinates across 64³ chunk boundaries."""
        pts = np.asarray(points, dtype=float)
        if (pts.shape[-1:] != (3,) or not np.isfinite(pts).all()
                or (pts < 0).any() or (pts >= SHAPE-1).any()):
            raise ValueError("Invalid global fiber XYZ")
        x = pts.reshape(-1, 3)
        base = x.astype(np.int32)
        frac = x - base
        out = np.zeros(len(x), float)
        if len(out):
            for offset in itertools.product([0,1], repeat=3):
                p = base + np.asarray(offset, np.int32)
                k = p // 64
                group = k[:,0] + 64*(k[:,1] + 64*k[:,2])
                order = group.argsort(kind="stable")
                starts = np.r_[0, 1+np.flatnonzero(np.diff(group[order]))]
                vals = np.empty(len(x), "u1")
                pos = p % 64
                for start, end in zip(starts, np.r_[starts[1:], len(order)]):
                    ids = order[start:end]
                    raw = self._get(*k[ids[0]])
                    vals[ids] = raw[tuple(pos[ids].T[::-1])]
                out += vals*np.where(offset, frac, 1-frac).prod(axis=1)
        return out.reshape(pts.shape[:-1])
