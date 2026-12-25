"""Select the ten widest endpoint spans, one seed per predicted label, without GT."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np


def choose(root, count=10):
    if count <= 0:
        raise ValueError("need a positive queue size")
    options = []
    for tree in root.findall("thing"):
        ident = int(re.search(r" id=(\d+) seed=", tree.attrib["name"])[1])
        nodes = tree.findall("nodes/node")
        ends = np.array([[int(node.attrib[k]) for k in "xyz"]
                         for node in (nodes[0], nodes[-1])])
        span2 = int(((ends[1] - ends[0]) ** 2).sum())
        options.append((-span2, int(tree.attrib["id"]), ident))
    if not options:
        raise ValueError("empty review file")
    used = set()
    result = []
    for neg, seed, ident in sorted(options):
        if ident not in used:
            result.append(dict(seed=seed, label=ident, span_vox=round((-neg)**.5, 3)))
            used.add(ident)
            if len(result) == count:
                break
    return result


def export_top(source, out, count=10):
    root = ET.parse(source).getroot()
    choices = choose(root, count)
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
    p.add_argument("--count", type=int, default=10)
    print(json.dumps(export_top(**vars(p.parse_args())), indent=2))
