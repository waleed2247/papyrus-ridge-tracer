"""Compare local CT strip fits on a common set of tasks. See STRIPS.md."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from mesh import Surface, measure
from track import start_frame, unwrap
from auto import fit, automatic, MODES, AUTO_MODES

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "review"))
from center_inputs import prepare, load_ct

ORDERS = json.loads((ROOT / "scores" / "profiles.json").read_text())


def attempt(ct, surface, path, adjusted, ct_start=False):
    if ct_start:
        frame, fits = automatic(ct, path, adjusted)
        if frame is None:
            return "no_local_plane", None
        if fits is None:
            return "edge_or_no_contrast", None
        anchor = surface.anchor(path[0])
        if anchor is None:
            return "no_anchor", None
        identity = anchor[2]
        start = path[0]
        truth = surface.scan(start, frame, identity, initial_limit=6.)
        modes = AUTO_MODES
    else:
        anchor = surface.anchor(path[0])
        if anchor is None:
            return "no_anchor", None
        start, normal, identity = anchor
        frame = start_frame(path, normal)
        if frame is None:
            return "steep", None
        truth = surface.scan(start, frame, identity)
        fits = fit(ct, start, frame, path, adjusted) if truth is not None else None
        modes = MODES
    if truth is None:
        return "insufficient_reference", None
    if fits is None:
        return "edge_or_no_contrast", None
    heights, used, active = fits
    target, competing, visible = truth
    row = dict(sheet=int(identity), visible=int(visible.sum()), used=used, refined_used=active,
               metrics={m: measure(q, *truth) for m, q in zip(modes, heights)})
    geom = dict(start=start, frame=frame, heights=heights, target=target,
                competing=competing, visible=visible)
    return row, geom


def mesh_data(path):
    with np.load(path, allow_pickle=False) as f:
        t, w, o = (f[k] for k in ("triangles_zyx", "winding", "origin_zyx"))
    h = hashlib.sha256()
    for a in (t, w, o):
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest(), Surface(t, w), o


def run(gt, cache, mesh, name, out, nml_dir=None, save_strips=False, ct_start=False):
    cube, seeds, options = prepare(name, gt, cache, nml_dir)
    ct = load_ct(cache, name)
    ref_sha, surface, origin = mesh_data(mesh / (name+".npz"))
    if not np.array_equal(seeds.origin_zyx, origin):
        raise ValueError("mesh offset mismatch")
    orders = ORDERS[name]["methods"]
    queues = {m: {i: j+1 for j, i in enumerate(orders[m]["order"])}
              for m in ("geometry", "mask", "ct")}
    attempts = collections.Counter()
    rows = []
    for seed in sorted(set().union(*queues.values())):
        for direction in (1, -1):
            orig = options[seed]["original"][::direction]
            adj = options[seed]["combined"][::direction]
            row, geom = attempt(ct, surface, orig, adj, ct_start)
            if geom is None:
                attempts[row] += 1
                continue
            attempts["eligible"] += 1
            row.update(seed=seed, direction=direction, rank={k: q.get(seed) for k, q in queues.items()})
            rows.append(row)
            if save_strips:
                slug = out / f"{name}_{seed}_{direction}.npz"
                coords, pixels = zip(*(unwrap(ct, geom["start"], geom["frame"], x)
                                       for x in geom["heights"]))
                with slug.open("xb") as f:
                    np.savez_compressed(f, coords_zyx=np.stack(coords), flat=np.stack(pixels),
                                        modes=AUTO_MODES if ct_start else MODES, origin_zyx=origin, **geom)
    return dict(name=name, mesh_sha256=ref_sha, counts=dict(attempts), tasks=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("gt", "cache", "mesh", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("cubes", nargs="*")
    p.add_argument("--nml-dir", type=Path)
    p.add_argument("--ct-start", action="store_true")
    p.add_argument("--save-strips", action="store_true")
    a = p.parse_args()
    names = a.cubes or sorted(n for n in ORDERS if (a.mesh / (n+".npz")).exists())
    if not names or not set(names) <= ORDERS.keys():
        p.error("no meshes or unknown cube")
    a.out.mkdir(exist_ok=True, parents=True)
    for name in names:
        target = a.out / (name+".json")
        if target.exists():
            raise FileExistsError(target)
        result = run(a.gt, a.cache, a.mesh, name, a.out, a.nml_dir, a.save_strips, a.ct_start)
        target.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False)+"\n")
        print(name, result["counts"], flush=True)
