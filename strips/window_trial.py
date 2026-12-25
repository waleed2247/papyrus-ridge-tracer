"""Apply the CT-start trial to the top 50 short proposals per cube."""
import argparse
import collections
import json
from pathlib import Path

import numpy as np

from experiment import attempt, mesh_data, ORDERS
from scan_windows import load, scan, rank, propose


def run(name, gt, cache, nml_dir, mesh):
    seeds, mask, ct = load(name, gt, cache, nml_dir)
    ref_sha, surface, origin = mesh_data(mesh / (name+".npz"))
    if not np.array_equal(seeds.origin_zyx, origin):
        raise ValueError("mesh offset mismatch")
    choices = rank(scan(seeds, mask, ct), 50)
    attempts = collections.Counter()
    rows = []
    for rank_id, q in enumerate(choices, 1):
        orig = seeds.fibers[q.seed-1].coords[q.start:q.stop]
        adj, _ = propose(q, seeds, mask, ct)
        for direction in (1, -1):
            row, geom = attempt(ct, surface, orig[::direction], adj[::direction], ct_start=True)
            if geom is None:
                attempts[row] += 1
                continue
            attempts["eligible"] += 1
            row.update(seed=q.seed, start=q.start, stop=q.stop, direction=direction, rank={"ct": rank_id})
            rows.append(row)
    return dict(name=name, mesh_sha256=ref_sha, counts=dict(attempts), tasks=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("gt", "cache", "nml_dir", "mesh", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("cubes", nargs="*")
    a = p.parse_args()
    names = a.cubes or sorted(n for n in ORDERS if (a.mesh / (n+".npz")).exists())
    if not names or not set(names) <= ORDERS.keys():
        p.error("no meshes or unknown cube")
    a.out.mkdir(exist_ok=True, parents=True)
    for name in names:
        target = a.out / (name+".json")
        if target.exists():
            raise FileExistsError(target)
        result = run(name, a.gt, a.cache, a.nml_dir, a.mesh)
        with target.open("x") as stream:
            stream.write(json.dumps(result, separators=(",", ":"), allow_nan=False)+"\n")
        print(name, result["counts"], flush=True)
