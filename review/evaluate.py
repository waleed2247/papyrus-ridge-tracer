"""Offline annotation comparison for unedited seeds. No changes to predictions."""
import argparse
from pathlib import Path
import json
import tempfile

import numpy as np
from scipy.spatial import cKDTree
from scrollgt.fibers.skeleton_io import parse_nml
from scrollgt.fibers.target import load_fiber_target

from to_nml import export
from check_nml import check
from shortlist import export_top
from consistent import export_consistent
from control import control


def sample(polyline, edges):
    # Both reference and prediction use <=1 voxel increments and include endpoints.
    a, b = polyline[edges[:, 0]], polyline[edges[:, 1]]
    n = np.maximum(1, np.ceil(np.linalg.norm(b - a, axis=1)).astype(int))
    i = np.repeat(np.arange(len(a)), n)
    t = (np.arange(len(i)) - (np.cumsum(n) - n)[i]) / n[i]
    return np.vstack((a[i] + t[:, None] * (b - a)[i], b[-1]))


def reference(skeleton, shape):
    points, ids = [], []
    for j, fiber in enumerate(skeleton.fibers):
        if len(fiber.edges) == 0:
            continue
        # Include every reference node even for unordered or branched edges.
        v = np.vstack((sample(fiber.coords, fiber.edges), fiber.coords))
        v = np.unique(v[np.all((v >= 0) & (v <= np.array(shape)-1), axis=1)], axis=0)
        points.append(v)
        ids.append(np.full(len(v), j))
    return cKDTree(np.vstack(points)), np.concatenate(ids)


def matches(tree, identities, prediction):
    # Reject a nearest-neighbour tie between different annotations.
    xyz = sample(prediction.coords, prediction.edges)
    d, idx = tree.query(xyz, k=2)
    who = identities[idx[:, 0]].copy()
    for i in np.flatnonzero(np.isclose(d[:, 0], d[:, 1], rtol=0, atol=1e-9)):
        neighbors = tree.query_ball_point(xyz[i], d[i, 0]+1e-9)
        if np.any(identities[neighbors] != who[i]):
            who[i] = -1
    result = {}
    for r in (2, 4):
        supported = (who == who[0]) & (who >= 0) & (d[:, 0] <= r)
        ok = supported[0] and supported[-1] and supported.mean() >= .90
        result[f"both90_at{r}"] = int(ok)
        result[f"every_at{r}"] = int(supported.all())
    return result


def evaluate(cube, run):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "seeds.nml"
        queue = Path(tmp) / "ten.nml"
        dataset = "example-for-evaluation"
        info = export(cube, run, path, dataset)
        check(cube, run, path, dataset)
        choice = export_top(path, queue)
        other = Path(tmp) / "consistent.nml"
        ranking = export_consistent(path, other, cube, run)
        # Access the manual annotations only after making the queue.
        gt, mask, meta = load_fiber_target(cube)
        seeds, top, geometry = [parse_nml(p, origin_zyx=tuple(meta["origin_zyx"])) for p in (path, queue, other)]
        if [a.id for a in top.fibers] != [q["seed"] for q in choice]:
            raise ValueError("shortlist round trip changed IDs")
        if [a.id for a in geometry.fibers] != [q["seed"] for q in ranking]:
            raise ValueError("geometry queue round trip changed IDs")
        tree, ids = reference(gt, mask.shape)
        scores = {s.id: matches(tree, ids, s) for s in seeds.fibers}
        def collect(subset):
            return dict(n=len(subset), **{k: sum(scores[s.id][k] for s in subset.fibers)
                                           for k in next(iter(scores.values()))})
        return dict(cube=meta["cube"], split=meta["split"], side=meta["size_class"],
                    edges=info["edges"], nodes=info["nodes"], ids=info["source_ids"],
                    skipped_large_boxes=info["skipped_large_boxes"],
                    matched_control=control(path, scores, ranking),
                    all_seeds=collect(seeds), top=collect(top), geometry=collect(geometry),
                    mean_span_top=round(np.mean([t["span_vox"] for t in choice]), 3),
                    mean_span_geometry=round(np.mean([t["span_vox"] for t in ranking]), 3),
                    min_top_span=choice[-1]["span_vox"], max_top_span=choice[0]["span_vox"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cube", type=Path)
    p.add_argument("run", type=Path)
    print(json.dumps(evaluate(**vars(p.parse_args())), indent=2))
