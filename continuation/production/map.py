"""Compare evaluated 15.2 mm extension maps. Usage: python map.py WORK OUT.svg"""
import argparse
from base64 import b64encode
import csv
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image


CASES = [(56, 0), (57, 0), (57, 1), (58, 0), (58, 1)]
METHODS = ("pilot", "wide", "transport", "expanded")
COLORS = ("#a2d9cc", "#cf502f", "#344960")


def load(work, method):
    folder = work / ("scored-" + method)
    with (folder / "scores.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    by_name = {r["case"]: r for r in rows}
    if len(rows) != len(by_name) or len(rows) != len(CASES):
        raise ValueError(f"Expected five distinct cases in {folder}")
    out = []
    for winding, loc in CASES:
        name = f"0139_w{winding:03d}__07_extend_side_k40_s320__L{loc}"
        row = by_name[name]
        with np.load(folder / (name + ".npz"), allow_pickle=False) as a:
            bad, covered = a["bad"], a["covered"]
        if (row["method"] != method or any(m.dtype != bool or m.shape != (320, 320)
                                          for m in (bad, covered)) or (~covered & ~bad).any()):
            raise ValueError(f"Invalid masks or method for {method}/{name}")
        counts = {"bad": bad.sum(), "uncovered": (~covered).sum(), "distant": (bad & covered).sum()}
        for start, end in ((0, 40), (40, 80), (80, 160), (160, 240), (240, 320)):
            counts[f"errors_{start}_{end}"] = bad[:, start:end].sum()
        if any(int(row[k]) != int(v) for k, v in counts.items()):
            raise ValueError(f"Score table disagrees with error map for {method}/{name}")
        values = [float(row[k]) for k in ("score", "wrong_pct", "published_G_score", "published_G_wrong_pct")]
        if (not all(0 <= v <= 100 for v in values)
                or abs(values[1] - 100 * bad.mean()) > .0050001):
            raise ValueError(f"Invalid percentages for {method}/{name}")
        labels = np.where(~covered, 2, bad.astype(np.uint8))
        out.append((values, labels))
    return out


def png(labels):
    img = Image.frombytes("P", labels.shape[::-1], labels.astype("u1").tobytes())
    img.putpalette(bytes.fromhex("".join(c[1:] for c in COLORS)))
    stream = BytesIO()
    img.save(stream, format="PNG", bits=2, optimize=True)
    return b64encode(stream.getvalue()).decode("ascii")


def render(columns):
    paper, ink, muted = "#f9faf8", "#132d35", "#435c66"
    left, size, gap, row_h = 214, 222, 20, 266
    width, height = left + 4*(size+gap) + 12, 1582
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="DejaVu Sans,sans-serif">',
           '<title>PHerc. 139 • Five 15.2 mm extensions, four methods, target-cell errors</title>',
           '<desc>Colors show cells passing the mesh test, too far from the mesh, or uncovered. '
           'This chart uses published GrowPatch totals. Each extension grows from left to right.</desc>',
           f'<rect width="{width}" height="{height}" fill="{paper}"/>']
    add = svg.append

    def text(x, y, value, sz=16, bold=False, fill=ink, anchor="start"):
        add(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{700 if bold else 400}" '
            f'fill="{fill}" text-anchor="{anchor}">{value}</text>')

    text(28, 43, "Where the extensions lose the reference surface", 30, True)
    text(width-32, 42, "PHerc. 139", 21, True, muted, "end")
    text(28, 77, "Each square covers 320 × 320 target cells, about 15.2 mm per side. Growth starts at the left edge.", 18, fill=muted)
    for color, x, label in zip(COLORS, (28, 265, 549), ("Passes mesh test", "Too far from reference", "Uncovered")):
        add(f'<rect x="{x}" y="98" width="21" height="21" fill="{color}"/>')
        text(x+31, 115, label, 17, True)
    text(width-32, 115, "Lower error is better", 17, True, muted, "end")
    text(28, 160, "Published G", 19, True)
    for j, method in enumerate(METHODS):
        text(left+j*(size+gap)+size//2, 160, method.capitalize(), 20, True, anchor="middle")
    for i, (winding, loc) in enumerate(CASES):
        y = 180 + i*row_h
        gscore, gerror = columns[0][i][0][2:]
        add(f'<path d="M28 {y-9}H{width-32}" stroke="#cedad9"/>')
        text(28, y+44, f"w{winding:03d}   L{loc}", 23, True)
        text(28, y+86, "GrowPatch", 17, True, muted)
        text(28, y+116, f"{gerror:.2f}% error", 20, True)
        text(28, y+144, f"{gscore:.2f} score", 17, fill=muted)
        for j, column in enumerate(columns):
            (score, error, gs, ge), labels = column[i]
            if (gs, ge) != (gscore, gerror):
                raise ValueError("Published GrowPatch totals disagree across methods")
            x = left + j*(size+gap)
            add(f'<image x="{x}" y="{y}" width="{size}" height="{size}" '
                f'xlink:href="data:image/png;base64,{png(labels)}"/>')
            text(x, y+245, f"{error:.2f}% error", 15, True)
            text(x+size, y+245, f"{score:.2f} score", 15, fill=muted, anchor="end")
    text(28, 1525, "Error includes uncovered and distant cells. Score is the benchmark’s separate 0–100 measure. Higher scores are better.", 16)
    text(28, 1550, "GrowPatch totals come from M. Nestorović’s benchmark. Reference geometry is a proxy for physical sheet identity.", 16, fill=muted)
    text(28, 1572, "Vesuvius Challenge / ESRF   ·   PHerc. 139   ·   scan 20250728140407   ·   CC BY-NC 4.0", 14, fill=muted)
    add("</svg>")
    return ("\n".join(svg)+"\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data = render([load(args.work, method) for method in METHODS])
    if len(data) >= 130000:
        raise ValueError("Figure exceeds the size budget")
    with args.out.open("xb") as f:
        f.write(data)
    print(args.out, len(data), "bytes")


if __name__ == "__main__":
    main()
