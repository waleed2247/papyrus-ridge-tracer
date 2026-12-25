"""Compare the same unedited paths and all frozen subvoxel proposals to annotations."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np
from center_inputs import INDEX, ROOT, prepare, verify
from evaluate import load_fiber_target, matches, reference


def fixed(tree, identities, seed, positions):
    """Both paths use the original edge interval counts and the same t values."""
    a, b = seed.edges.T
    lengths = np.linalg.norm(seed.coords[b] - seed.coords[a], axis=1)
    counts = np.maximum(1, np.ceil(lengths).astype(int))
    i = np.repeat(np.arange(len(a)), counts)
    t = (np.arange(len(i)) - (np.cumsum(counts) - counts)[i]) / counts[i]
    p, q = positions[a], positions[b]
    xyz = np.vstack((p[i] + t[:, None] * (q - p)[i], q[-1]))
    d, idx = tree.query(xyz, k=2)
    who = identities[idx[:, 0]].copy()
    for j in np.flatnonzero(np.isclose(d[:, 0], d[:, 1], rtol=0, atol=1e-9)):
        neighbors = tree.query_ball_point(xyz[j], d[j, 0] + 1e-9)
        if np.any(identities[neighbors] != who[j]):
            who[j] = -1
    supported = (who == who[0]) & (who >= 0) & (d[:, 0] <= 2)
    ends = supported[0] and supported[-1]
    return dict(fixed_at2=int(ends and supported.mean() >= .9), endpoints_at2=int(ends))


def paired(base, adjusted):
    return dict(gained=int(np.sum(adjusted > base)), lost=int(np.sum(adjusted < base)))


def assess(name, gt, ct, nml_dir=None):
    cube, seeds, choices = prepare(name, gt, ct, nml_dir)
    verify(cube / "skeleton.npz", INDEX[name]["inputs"]["skeleton.npz"])
    gt_skeleton, mask, _ = load_fiber_target(cube)
    tree, ids = reference(gt_skeleton, mask.shape)
    del mask
    methods = list(next(iter(choices.values())))
    scores = {m: [] for m in methods}
    for seed in seeds.fibers:
        if seed.id not in choices:
            continue
        for method, coords in choices[seed.id].items():
            row = matches(tree, ids, replace(seed, coords=coords))
            if method in ("original", "combined"):
                row.update(fixed(tree, ids, seed, coords))
            if method == "original" and row["both90_at2"] != row["fixed_at2"]:
                raise ValueError("fixed-count reference sampling mismatch")
            scores[method].append(row)
    counts = {m: {k: sum(r[k] for r in rows) for k in rows[0]} for m, rows in scores.items()}

    def column(method, key):
        return np.array([r[key] for r in scores[method]])

    changes = {m: {k: paired(column(m, k), column("combined", k)) for k in counts[m]}
               for m in methods if m != "combined"}
    return dict(n=len(choices), counts=counts, combined_vs=changes)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gt", type=Path)
    p.add_argument("ct", type=Path)
    p.add_argument("cube", choices=sorted(INDEX) + ["all"])
    p.add_argument("--nml-dir", type=Path)
    args = p.parse_args()
    expected = json.loads((ROOT / "scores" / "centers.json").read_text())
    for name in (sorted(INDEX) if args.cube == "all" else [args.cube]):
        if assess(name, args.gt, args.ct, args.nml_dir) != expected[name]:
            raise ValueError(f"reproduction failed for {name}")
        print(name, "matched all counts and paired changes", flush=True)
