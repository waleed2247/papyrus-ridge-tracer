"""Post hoc 256-cube diagnostic. Use shipped weights, never refit or edit predictions."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import argparse
import gc
import json
import sys
import tempfile

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "portable"), str(ROOT / "review"), str(ROOT)]
import ridge.trace as tracer
from ridge2.trace_v2 import trace_v2
from to_nml import export
from check_nml import check
from recenter import proposals
from profile_rank import features, rank
from evaluate import load_fiber_target, matches, reference, sample, parse_nml
from reproduce import verify
from fetch_ct import load_ct

INDEX = json.loads((ROOT / "manifest.json").read_text())["cubes"]
FINGERPRINTS = json.loads((ROOT / "review/center_inputs.json").read_text())
MODEL = json.loads((ROOT / "review/profiles.json").read_text())["ct"]
NATIVE = tracer.detect


def all_directions(mask):
    """Compare local support with all other axis families, including Y."""
    density = gaussian_filter(mask.astype(np.float32), 1.75)
    for axis in range(3):
        size = [3, 3, 3]
        size[axis] = 1
        high = density == maximum_filter(density, size)
        p = np.argwhere(high & mask & (density > .14))
        family, tangent = tracer._directions(density, p, axis)
        keep = np.ones(len(p), dtype=bool)
        for j in range(3):
            if j != axis:
                competitor, _ = tracer._directions(density, p, j)
                keep &= family > competitor
        yield axis, p[keep], tangent[keep]


def run(name, folder, cube, ct, mask, alternative):
    tracer.detect = all_directions if alternative else NATIVE
    try:
        labels, unresolved = trace_v2(mask)
    finally:
        tracer.detect = NATIVE
    np.save(folder / "labels.npy", labels)
    np.savez(folder / "unresolved.npz", shape=mask.shape, packed=np.packbits(unresolved))
    del unresolved
    path = folder / ("three.nml" if alternative else "original.nml")
    export(cube, folder, path, "local-frame-check")
    check(cube, folder, path, "local-frame-check")
    if not alternative:
        verify(path, FINGERPRINTS[name])
    origin = json.loads((cube / "meta.json").read_text())["origin_zyx"]
    seeds = parse_nml(path, origin_zyx=tuple(origin))
    options = proposals(seeds, mask.view("u1"), ct, name)
    data = features(path, cube, ct)
    if set(data["seed"]) != set(options):
        raise ValueError("eligibility mismatch")
    records = {}
    for i, (seed, label) in enumerate(zip(data["seed"], data["label"])):
        f = seeds.fibers[int(seed)-1]
        records[int(seed)] = dict(raw=f, adjusted=replace(f, coords=options[int(seed)]["combined"]),
                                  label=int(label), X=data["X"][i], span=data["span"][i],
                                  y=int(np.argmax(abs(f.coords[0]-f.coords[-1])) == 1))
    return records, labels


def merged(base, extra, native_labels):
    """Keep all native competitors and use a common label space for the union."""
    pool = base.copy()
    def identity(f):
        return min(f.coords.tobytes(), f.coords[::-1].tobytes())
    seen = {identity(r["raw"]) for r in base.values()}
    offset = max(base)
    for i, r in extra.items():
        f = r["raw"]
        signature = identity(f)
        if signature in seen:
            continue
        seen.add(signature)
        points = np.rint(sample(f.coords, f.edges)).astype(int)
        tags = native_labels[tuple(points.T)]
        if not tags.min() > 0:
            raise ValueError("path left native foreground")
        pool[i + offset] = dict(r, label=int(np.bincount(tags).argmax()))
    return pool


def queue(records):
    data = dict(seed=np.array(list(records)))
    for key in ("label", "span", "X"):
        data[key] = np.array([v[key] for v in records.values()])
    return [a["seed"] for a in rank(data, MODEL, count=50)]


def evaluate(records, selected, tree, ids, matched):
    rows = []
    for i, r in records.items():
        f = r["adjusted"]
        result = matches(tree, ids, f)
        gt = int(ids[tree.query(f.coords[0])[1]])
        rows.append(dict(seed=i, label=r["label"], y=r["y"], gt=gt, **result))

    def counts(subset):
        ans = dict(n=len(subset), y=sum(q["y"] for q in subset),
                   labels=len({q["label"] for q in subset}))
        for tol in (2, 4):
            successful = [q for q in subset if q[f"both90_at{tol}"]]
            labels = [q["label"] for q in successful]
            fibers = [q["gt"] for q in successful]
            maximum = 0
            if successful:
                graph = coo_matrix((np.ones(len(fibers)), (labels, fibers))).tocsr()
                maximum = int((maximum_bipartite_matching(graph, perm_type="column") >= 0).sum())
            ans[f"r{tol}"] = dict(paths=len(successful), labels=len(set(labels)),
                                   fibers=len(set(fibers)), possible=maximum,
                                   y=sum(q["y"] for q in successful))
        return ans

    return dict(all=counts(rows), ten=counts([q for q in rows if q["seed"] in selected[:10]]),
                fifty=counts([q for q in rows if q["seed"] in selected]),
                matched=counts([q for q in rows if q["seed"] in selected[:matched]]), order=selected)


def experiment(case):
    name, gt, ct_path = case
    info = INDEX[name]
    cube = gt / "data" / ("fibers_" + name)
    for f in ("mask.npz", "meta.json"):
        verify(cube / f, info["inputs"][f])
    ct = load_ct(ct_path, name)
    mask = tracer.load_mask(cube / "mask.npz")
    with tempfile.TemporaryDirectory() as tmp:
        native, labels = run(name, Path(tmp), cube, ct, mask, False)
        extra, other = run(name, Path(tmp), cube, ct, mask, True)
        del other
        pools = dict(native=native, three=extra, union=merged(native, extra, labels))
        del labels
    queues = {k:queue(v) for k,v in pools.items()}
    del ct, mask
    expected = json.loads((ROOT / "scores/profiles.json").read_text())[name]["methods"]["ct"]
    if queues["native"] != expected["order"]:
        raise ValueError("native queue mismatch")
    verify(cube / "skeleton.npz", info["inputs"]["skeleton.npz"])
    ground, original, _ = load_fiber_target(cube)
    tree, ids = reference(ground, original.shape)
    # Post hoc equal-queue check. Use the shortest available prefix on each cube.
    matched = min(map(len, queues.values()))
    result = {k:evaluate(pool,queues[k],tree,ids,matched) for k,pool in pools.items()}
    expected = json.loads((ROOT / "scores/priority.json").read_text())[name]
    all_expected = json.loads((ROOT / "scores/centers.json").read_text())[name]
    for tol in (2,4):
        for section in ("ten", "fifty", "all"):
            truth = (all_expected["counts"]["combined"][f"both90_at{tol}"] if section == "all"
                     else expected[section][f"both90_at{tol}"]["count"])
            if result["native"][section][f"r{tol}"]["paths"] != truth:
                raise ValueError(f"unexpected native count for {name}")
    gc.collect()
    return name, result


def main(gt, ct, out, jobs):
    out.mkdir(parents=True,exist_ok=False)
    cases = sorted((c,gt,ct) for c,r in INDEX.items() if r["side"] == 256)
    cases.sort(key=lambda item:INDEX[item[0]]["archive_stage"] != "development")
    if len(cases) != 10:
        raise ValueError("expected ten 256 cubes")
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for name, row in pool.map(experiment,cases):
            (out / (name+".json")).write_text(json.dumps(row,indent=2)+"\n")
            print(name,*[(r["all"]["n"], r["all"]["r2"]["possible"], r["ten"]["r2"]["paths"],
                          r["ten"]["r4"]["paths"]) for r in row.values()],flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("gt","ct","out"):
        p.add_argument(key,type=Path)
    p.add_argument("--jobs",type=int,choices=[1,2],default=1)
    main(**vars(p.parse_args()))
