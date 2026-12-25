"""Read an unedited export back with ScrollGT and verify all nodes and chords."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np

from to_nml import load


def check(cube, run, out, dataset):
    from scrollgt.fibers.skeleton_io import origin_from_stem, parse_nml

    name, origin, scale, labels, uncertain = load(cube, run)
    skeleton = parse_nml(out, origin_zyx=origin_from_stem(name))
    root = ET.parse(out).getroot()
    if (skeleton.origin_zyx != origin or skeleton.scale_um != (scale,) * 3
            or root.find("parameters/scale").get("unit") != "micrometer"
            or root.find("parameters/experiment").get("name") != dataset):
        raise ValueError("frame or dataset mismatch")
    if (not skeleton.fibers or len(skeleton) != len(root.findall("thing"))
            or skeleton.n_nodes != len(root.findall(".//node"))
            or skeleton.n_edges != len(root.findall(".//edge"))):
        raise ValueError("empty or incomplete parse")
    current = 0
    for i, fiber in enumerate(skeleton.fibers, 1):
        match = re.fullmatch(rf"UNREVIEWED {name} id=(\d+) seed={i}", fiber.name)
        if not match or fiber.id != i or len(fiber) < 2:
            raise ValueError("invalid seed identity")
        ident = int(match[1])
        order = np.arange(len(fiber))
        if (ident < 1 or not fiber.in_bounds_mask(labels.shape).all()
                or not np.array_equal(fiber.node_ids, current + order + 1)
                or not np.array_equal(fiber.edges, np.column_stack((order[:-1], order[1:])))):
            raise ValueError("bad graph or coordinates")
        current += len(fiber)
        for p, q in zip(fiber.coords[:-1].astype(int), fiber.coords[1:].astype(int)):
            lower = np.minimum(p, q)
            upper = np.maximum(p, q) + 1
            box = tuple(map(slice, lower, upper))
            if np.array_equal(p, q) or uncertain[box].any() or (labels[box] != ident).any():
                raise ValueError(f"invalid edge in {fiber.name}")
    return dict(cube=name, trees=len(skeleton), nodes=current, verified_edges=skeleton.n_edges)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cube", type=Path)
    p.add_argument("run", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--dataset", required=True)
    print(json.dumps(check(**vars(p.parse_args())), indent=2))
