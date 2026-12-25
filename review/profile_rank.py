"""Rank existing UNREVIEWED Ridge paths using local cross-sections, without moving nodes."""
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np
from scipy.ndimage import map_coordinates

from to_nml import packed_mask


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    if np.any(n < 1e-8):
        raise ValueError("degenerate path")
    return v / n


def sections(p):
    """A moving transverse frame on an open polyline in voxel coordinates."""
    steps = np.diff(p, axis=0)
    distance = np.r_[0., np.linalg.norm(steps, axis=1).cumsum()]
    t = np.linspace(0, distance[-1], 25)

    def position(offset):
        return np.stack([np.interp(t + offset, distance, v) for v in p.T], axis=1)

    center = position(0)
    axis = unit(position(5) - position(-5))
    u = unit(np.cross(axis, np.eye(3)[np.argmin(abs(axis), axis=1)]))
    v = np.cross(axis, u)
    angle = (np.pi / 6) * np.arange(12)[:, None]
    rays = u[:, None] * np.cos(angle) + v[:, None] * np.sin(angle)
    rings = center[:, None, None] + rays[:, None] * np.array([1.5, 3, 5, 8])[:, None, None]
    xyz = np.concatenate((center[:, None], rings.reshape(25, -1, 3)), axis=1)
    span = np.linalg.norm(p[-1] - p[0])
    change = np.linalg.norm(np.diff(unit(steps), axis=0), axis=1)
    geometry = [np.log(span), distance[-1] / span, change.mean(), change.max(),
                np.linalg.norm(np.diff(axis, axis=0), axis=1).mean(), len(p)/distance[-1]]
    return xyz, geometry


def describe(volume, points, window):
    x = map_coordinates(volume, np.moveaxis(points, -1, 0), output=np.float64,
                        order=1, mode="nearest", prefilter=False)
    x = (x - window[0]) / (window[1] - window[0])
    core = x[:, 0]
    rings = x[:, 1:].reshape(len(x), 4, 12)
    mean = rings.mean(axis=2)
    asym = np.abs(rings[:, :, :6] - rings[:, :, 6:]).mean(axis=2)
    spread = rings.std(axis=2)
    fields = np.column_stack((core, mean, core[:, None] - mean, asym, spread))
    return np.concatenate((fields.mean(axis=0), fields.std(axis=0),
                           np.abs(np.diff(fields, axis=0)).mean(axis=0),
                           fields[[0, -1]].mean(axis=0)))


def features(path, cube, ct=None):
    """For use on complete, checked to_nml exports in the cube's frame."""
    meta = json.loads((cube / "meta.json").read_text())
    shape = tuple(meta["shape"])
    origin = np.array(meta["origin_zyx"])
    mask = packed_mask(cube / "mask.npz", shape).view(np.uint8)
    if ct is not None:
        if ct.shape != shape or ct.dtype != np.uint8:
            raise ValueError("expected aligned uint8 CT")
        window = np.percentile(ct[::4, ::4, ::4], [5, 95])
        if window[0] >= window[1]:
            raise ValueError("insufficient CT contrast")
    data = []
    for i, tree in enumerate(ET.parse(path).findall("thing"), 1):
        name = re.fullmatch(rf"UNREVIEWED {re.escape(meta['cube'])} id=(\d+) seed={i}",
                            tree.attrib["name"])
        if not name or int(tree.attrib["id"]) != i:
            raise ValueError("expected unedited full NML for this cube")
        p = np.array([[int(n.attrib[k]) for k in "zyx"] for n in tree.findall("nodes/node")]) - origin
        if len(p) < 2 or np.any(p < 0) or np.any(p >= shape) or not mask[tuple(p.T)].all():
            raise ValueError("unexpected node")
        span = np.linalg.norm(p[0] - p[-1])
        if span < 50:
            continue
        if len(p) < 3:
            raise ValueError("expected Ridge control points")
        grid, g = sections(p)
        x = np.r_[g, describe(mask, grid, [0., 1.])]
        if ct is not None:
            x = np.r_[x, describe(ct, grid, window)]
        data.append((i, int(name[1]), span, x))
    if not data:
        raise ValueError("no eligible seed")
    ids, labels, spans, X = zip(*data)
    return dict(seed=np.array(ids), label=np.array(labels), span=np.array(spans), X=np.array(X))


def rank(data, model, count=10):
    """Keep the first path for each distinct source label."""
    if count <= 0:
        raise ValueError("need positive count")
    x = data["X"]
    weights = np.array(model["weights"])
    if weights.shape != (x.shape[1],):
        raise ValueError("model and features disagree")
    values = (x - model["mean"]) / model["scale"] @ weights + model["intercept"]
    if not np.isfinite(values).all():
        raise ValueError("nonfinite score")
    used, selected = set(), []
    for j in np.lexsort((data["seed"], -values)):
        label = int(data["label"][j])
        if label in used:
            continue
        selected.append(dict(seed=int(data["seed"][j]), label=label,
                             span_vox=round(float(data["span"][j]), 3),
                             score=round(float(values[j]), 7)))
        used.add(label)
        if len(selected) == count:
            break
    return selected


def save_queue(path, choices, dest):
    root = ET.parse(path).getroot()
    trees = {int(t.attrib["id"]): t for t in root.findall("thing")}
    start = list(root).index(root.find("thing"))
    for t in trees.values():
        root.remove(t)
    for i, item in enumerate(choices):
        root.insert(start + i, trees[item["seed"]])
    with dest.open("xb") as f:
        ET.ElementTree(root).write(f, encoding="utf-8", xml_declaration=True)
