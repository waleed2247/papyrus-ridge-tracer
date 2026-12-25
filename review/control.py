"""Compare geometry choices with unselected, span-matched NML review seeds."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np
from scipy.optimize import linear_sum_assignment


def pairs(path, ranking):
    """Maximize distinct matched labels, then minimize total relative span error."""
    options = {}
    for t in ET.parse(path).findall("thing"):
        seed = int(t.attrib["id"])
        label = int(re.search(r" id=(\d+) seed=", t.attrib["name"])[1])
        nodes = t.findall("nodes/node")
        ends = np.array([[int(n.attrib[k]) for k in "xyz"]
                         for n in (nodes[0], nodes[-1])])
        span = float(np.linalg.norm(ends[1] - ends[0]))
        if span >= 50:
            options[seed] = (label, span)
    chosen = [int(row["seed"]) for row in ranking]
    used = {options[s][0] for s in chosen}
    if len(used) != len(chosen):
        raise ValueError("expected one selected seed per label")
    labels = sorted({label for label, _ in options.values()} - used)
    col = {label: j for j, label in enumerate(labels)}
    n = len(chosen)
    # One dummy per selection. One extra unmatched pair costs more than the
    # largest possible sum of span errors on all n matched pairs.
    cost = np.full((n, len(labels) + n), np.inf)
    cost[:, len(labels):] = n + 1
    best = {}
    for i, seed in enumerate(chosen):
        span = options[seed][1]
        for alt, (label, length) in sorted(options.items()):
            if label in used:
                continue
            err = abs(length - span) / span
            j = col[label]
            if err <= .10 and err < cost[i, j]:
                cost[i, j] = err
                best[i, j] = alt
    rows, cols = linear_sum_assignment(cost)
    return [(chosen[i], best[i, j], options[chosen[i]][1], options[best[i, j]][1])
            for i, j in zip(rows, cols) if j < len(labels)]


def control(path, scores, ranking):
    matched = pairs(path, ranking)
    # The assignment above cannot access the scores.
    by_id = {int(s): row for s, row in scores.items()}
    result = dict(selected=len(ranking), matched=len(matched),
                  span_selected_sum=round(sum(a for _, _, a, _ in matched), 3),
                  span_control_sum=round(sum(b for _, _, _, b in matched), 3),
                  max_relative_error=round(max((abs(a-b)/a for _, _, a, b in matched),
                                               default=0), 6))
    for key in ("both90_at2", "every_at2", "both90_at4", "every_at4"):
        counts = [(int(by_id[i][key]), int(by_id[j][key])) for i, j, _, _ in matched]
        result[key] = dict(selected=sum(a for a, _ in counts), control=sum(b for _, b in counts),
                           selected_only=counts.count((1, 0)), control_only=counts.count((0, 1)))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path, help="full NML, before selection")
    p.add_argument("scores", type=Path, help="per-tree scores JSON keyed by tree ID")
    p.add_argument("ranking", type=Path, help="JSON list from consistent.py")
    args = p.parse_args()
    print(json.dumps(control(args.path, json.loads(args.scores.read_text()),
                             json.loads(args.ranking.read_text())), indent=2))
