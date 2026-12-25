"""Choose unreviewed NML seeds by local thickness consistency and smoothness."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np


# Sample through the original predicted labels. Neither reference paths nor the
# corresponding skeleton file are read. Trim each ball at the cube boundary.
_grid = np.mgrid[-6:7, -6:7, -6:7].reshape(3, -1).T
BALL = _grid[np.sum(_grid**2, axis=1) <= 36]


def cost(p, ident, labels):
    """Lower costs favor steady thickness and small successive direction changes."""
    if (len(p) < 3 or ident < 1 or np.any(p < 0) or np.any(p >= labels.shape)
            or not np.all(labels[tuple(p.T)] == ident)):
        raise ValueError("node outside predicted label or too few control points")
    delta = np.diff(p.astype(float), axis=0)
    length = np.linalg.norm(delta, axis=1)
    if np.any(length == 0):
        raise ValueError("zero length edge")
    direction = delta / length[:, None]
    bend = np.linalg.norm(np.diff(direction, axis=0), axis=1).mean()
    density = np.empty(len(p), dtype=float)
    for j in range(0, len(p), 32):
        neighbors = p[j:j+32, None, :] + BALL
        valid = ((neighbors >= 0) & (neighbors < labels.shape)).all(axis=2)
        neighbors.clip(0, np.array(labels.shape) - 1, out=neighbors)
        inside = labels[tuple(np.moveaxis(neighbors, 2, 0))] == ident
        density[j:j+32] = (inside & valid).sum(1) / valid.sum(1)
    return float(density.std() + 0.05 * bend)


def choose_consistent(root, cube, run, count=10):
    """Run after check_nml.py on an unedited export. Can return fewer than count."""
    if count <= 0:
        raise ValueError("need a positive queue size")
    meta = json.loads((cube / "meta.json").read_text(encoding="utf-8"))
    origin = np.asarray(meta["origin_zyx"], dtype=int)
    labels = np.load(run / "labels.npy", allow_pickle=False, mmap_mode="r")
    if labels.shape != tuple(meta["shape"]) or labels.dtype != np.int32:
        raise ValueError("prediction and frame must agree")
    options = []
    for tree in root.findall("thing"):
        seed = int(tree.attrib["id"])
        match = re.fullmatch(rf"UNREVIEWED {re.escape(meta['cube'])} id=(\d+) seed={seed}",
                             tree.attrib["name"])
        if not match:
            raise ValueError("seed ID or cube mismatch")
        ident = int(match[1])
        nodes = tree.findall("nodes/node")
        p = np.array([[int(node.attrib[k]) for k in "zyx"] for node in nodes]) - origin
        span = float(np.linalg.norm(p[0] - p[-1]))
        if span >= 50:
            options.append((cost(p, ident, labels), seed, ident, span))
    used = set()
    result = []
    for value, seed, ident, span in sorted(options):
        if ident not in used:
            result.append(dict(seed=seed, label=ident, span_vox=round(span, 3),
                               cost=round(value, 8)))
            used.add(ident)
            if len(result) == count:
                break
    return result


def export_consistent(source, out, cube, run, count=10):
    root = ET.parse(source).getroot()
    choices = choose_consistent(root, cube, run, count)
    if not choices:
        raise ValueError("no seed spans 50 voxels")
    by_id = {int(t.attrib["id"]): t for t in root.findall("thing")}
    at = list(root).index(root.find("thing"))
    for t in list(by_id.values()):
        root.remove(t)
    for rank, item in enumerate(choices):
        root.insert(at + rank, by_id[item["seed"]])
    with out.open("xb") as f:
        ET.ElementTree(root).write(f, encoding="utf-8", xml_declaration=True)
    return choices


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="unedited checked NML")
    p.add_argument("out", type=Path)
    p.add_argument("cube", type=Path, help="ScrollGT directory with meta.json")
    p.add_argument("run", type=Path, help="directory with labels.npy from v2.1")
    p.add_argument("--count", type=int, default=10)
    print(json.dumps(export_consistent(**vars(p.parse_args())), indent=2))
