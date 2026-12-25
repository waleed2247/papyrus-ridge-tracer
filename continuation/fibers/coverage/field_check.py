"""Quantify Zarr fill exposure at valid target sites on the three sampling planes."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np

from coverage_field import Field, HERE
from measure import extension, geometry


def uses_fill(field_xyz, fill):
    """Conservatively flag a point if any trilinear interpolation corner is filled."""
    low = field_xyz.astype(int) // 64
    high = (field_xyz.astype(int) + 1) // 64
    hit = np.zeros(len(field_xyz), bool)
    for corner in itertools.product((0, 1), repeat=3):
        hit |= fill[tuple(np.where(corner, high, low).T[::-1])]
    return hit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("cache", "cases", "pred"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    field = Field(a.cache)
    empty = hashlib.sha256(b"").hexdigest()
    fill = np.zeros((151, 52, 52), bool)
    for key, sha in field.hashes.items():
        if sha == empty:
            fill[tuple(map(int, key.split("_")))] = True
    groups = json.loads((HERE / "chunks_by_case.json").read_text())
    print("case,valid_nodes,minus16,center,plus16")
    for name, keys in groups.items():
        with np.load(a.pred/(name+".npz"), allow_pickle=False) as q:
            with np.load(a.cases/name/"arrays.npz", allow_pickle=False) as src:
                xyz, valid = extension(q["Q"], q["VQ"], src["K"], src["S"])
        normal, ok = geometry(xyz, valid)
        ok[:, :8] = False
        counts = [0, 0, 0]
        if any(field.hashes[k] == empty for k in keys):
            for i, step in enumerate((-16, 0, 16)):
                points = field.to_field(xyz[ok]+step*normal[ok])
                counts[i] = uses_fill(points, fill).sum()
        print(name, ok.sum(), *counts, sep=",")


if __name__ == "__main__":
    main()
