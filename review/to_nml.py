"""Generate editable, unreviewed WEBKNOSSOS seeds from a v2 ScrollGT run."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np
from scipy import ndimage as ndi


def packed_mask(path, shape):
    with np.load(path, allow_pickle=False) as src:
        size, bits = src["shape"], src["packed"]
    n = math.prod(shape)
    if (size.dtype.kind not in "iu" or not np.array_equal(size, shape)
            or bits.dtype != np.uint8 or bits.shape != ((n + 7) // 8,)):
        raise ValueError(f"invalid packed volume {path}")
    return np.unpackbits(bits, count=n).reshape(shape).view(bool)


def load(cube, run):
    meta = json.loads((cube / "meta.json").read_text(encoding="utf-8"))
    name = meta["cube"]
    match = re.fullmatch(r"s\d+_(\d+)_(\d+)_(\d+)_(\d+)", name)
    if not match:
        raise ValueError("expected ScrollGT cube identifier")
    z, y, x, side = map(int, match.groups())
    origin, shape = (z, y, x), (side,) * 3
    spacing = float(meta["voxel_size_um"])
    if (meta["origin_zyx"] != list(origin) or meta["shape"] != list(shape)
            or side < 1 or side > 512 or not math.isfinite(spacing) or spacing <= 0):
        raise ValueError("cube identifier and frame metadata disagree or scale is invalid")
    labels = np.load(run / "labels.npy", mmap_mode="r", allow_pickle=False)
    if labels.shape != shape or labels.dtype != np.int32:
        raise ValueError("expected int32 labels matching the cube")
    mask = packed_mask(cube / "mask.npz", shape)
    uncertain = packed_mask(run / "unresolved.npz", shape)
    for i in range(side):
        if (labels[i].min() < 0 or not np.array_equal(labels[i] > 0, mask[i])
                or np.any(uncertain[i] & ~mask[i])):
            raise ValueError("invalid labels, mismatched foreground or uncertainty outside mask")
    # scipy.find_objects allocates slots up to max ID. Refuse corrupt sparse inputs.
    if labels.max() > 1_000_000:
        raise ValueError("ID range exceeds the exporter limit")
    return name, origin, spacing, labels, uncertain


def centers(component):
    """One medial candidate per simple section along the longest box axis."""
    axis = int(np.argmax(component.shape))
    a = np.moveaxis(component, axis, 0)
    # Count 4-connected islands independently in each section.
    stencil = np.zeros((3, 3, 3), bool)
    stencil[1] = ndi.generate_binary_structure(2, 1)
    islands, _ = ndi.label(a, structure=stencil)
    counts = np.zeros(len(a), dtype=int)
    for box in ndi.find_objects(islands):
        counts[box[0].start] += 1
    depth = ndi.distance_transform_edt(np.pad(a, 1))[1:-1, 1:-1, 1:-1]
    k, u, v = np.nonzero(a)
    mass = np.bincount(k)
    # Every section has at least one voxel because this is a connected component.
    score = sum((w - (np.bincount(k, weights=w) / mass)[k])**2 for w in (u, v))
    order = np.lexsort((score, -depth[k, u, v], k))
    best = order[np.cumsum(mass) - mass]
    points = np.column_stack((k[best], u[best], v[best]))
    order_zyx = np.argsort([axis] + [d for d in range(3) if d != axis])
    return points[:, order_zyx], counts == 1


def filled(a, p, q):
    """A sufficient test covering every voxel touched by a candidate chord."""
    return a[tuple(slice(min(i, j), max(i, j) + 1) for i, j in zip(p, q))].all()


def paths(component, minimum):
    points, simple = centers(component)
    start = 0
    for stop in range(1, len(points) + 1):
        if (stop < len(points) and simple[stop - 1] and simple[stop]
                and np.max(abs(points[stop] - points[stop - 1])) <= 2
                and filled(component, points[stop - 1], points[stop])):
            continue
        if stop - start >= minimum:
            # Reduce edits by retaining the furthest safe control point up to
            # eight planes ahead. Keep every chord near the original centers.
            i = start
            keep = [i]
            while i < stop - 1:
                j = min(i + 8, stop - 1)
                while j > i + 1:
                    if filled(component, points[i], points[j]):
                        line = np.linspace(points[i], points[j], j - i + 1)
                        if abs(points[i:j + 1] - line).max() <= 1:
                            break
                    j -= 1
                keep.append(j)
                i = j
            yield points[keep]
        start = stop


def candidates(labels, uncertain, minimum, skipped):
    for ident, box in enumerate(ndi.find_objects(labels), 1):
        if box is None or max(s.stop - s.start for s in box) < minimum:
            continue
        # Never reconnect across background, other IDs or unresolved voxels.
        parts, _ = ndi.label((labels[box] == ident) & ~uncertain[box])
        for part, sub in enumerate(ndi.find_objects(parts), 1):
            shape = [s.stop - s.start for s in sub]
            if max(shape) < minimum:
                continue
            if math.prod(shape) > 4_000_000:
                skipped.append(ident)
                continue
            offset = np.array([s.start + t.start for s, t in zip(box, sub)])
            for points in paths(parts[sub] == part, minimum):
                yield ident, points + offset


def export(cube, run, out, dataset, minimum=24):
    if minimum < 2 or not dataset.strip() or not dataset.isprintable():
        raise ValueError("need a dataset name and at least two consecutive sections")
    if out.exists():
        raise FileExistsError(out)
    name, origin, spacing, labels, uncertain = load(cube, run)
    root = ET.Element("things")
    params = ET.SubElement(root, "parameters")
    ET.SubElement(params, "experiment", name=dataset, description=f"UNREVIEWED v2 seeds {name}")
    scale = str(spacing)
    ET.SubElement(params, "scale", x=scale, y=scale, z=scale, unit="micrometer")
    count = trees = 0
    ids = set()
    skipped = []
    for ident, points in candidates(labels, uncertain, minimum, skipped):
        trees += 1
        ids.add(ident)
        tree = ET.SubElement(root, "thing", id=str(trees),
                             name=f"UNREVIEWED {name} id={ident} seed={trees}")
        nodes, edges = ET.SubElement(tree, "nodes"), ET.SubElement(tree, "edges")
        for i, (z, y, x) in enumerate(points + origin):
            count += 1
            ET.SubElement(nodes, "node", id=str(count), x=str(x), y=str(y), z=str(z))
            if i:
                ET.SubElement(edges, "edge", source=str(count - 1), target=str(count))
        ET.SubElement(tree, "metadata")
    for tag in ("branchpoints", "comments", "groups"):
        ET.SubElement(root, tag)
    if not trees:
        raise ValueError("no qualifying seeds, no NML written")
    ET.indent(root)
    payload = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    with out.open("xb") as f:
        f.write(payload)
    return dict(cube=name, dataset=dataset, minimum_sections=minimum,
                skipped_large_boxes=len(skipped),
                excluded_uncertain_voxels=int(uncertain.sum()), source_ids=len(ids),
                trees=trees, nodes=count, edges=count - trees,
                sha256=hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cube", type=Path, help="ScrollGT directory with mask.npz and meta.json")
    p.add_argument("run", type=Path, help="v2 output with labels.npy and unresolved.npz")
    p.add_argument("out", type=Path, help="new .nml path")
    p.add_argument("--dataset", required=True, help="exact WEBKNOSSOS full-scroll dataset name")
    p.add_argument("--minimum", type=int, default=24, help="minimum consecutive sections")
    print(json.dumps(export(**vars(p.parse_args())), indent=2))
