"""Render paired GrowPatch error maps from score tables and masks only.

python direct_map.py WORK OUT.svg [--first-two]
"""
import argparse
from base64 import b64encode
import csv
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image


TRIALS = (("A", 56, 0), ("B", 57, 1), ("C", 57, 0), ("D", 58, 0), ("E", 58, 1))
METHODS = ("growpatch", "snap", "smooth")
ERROR = ("#adddd2", "#cb4e29", "#304960")
CHANGE = ("#dfe4e6", "#006b65", "#b5205a")


def read(work, trial, method):
    letter, winding, loc = trial
    name = f"0139_w{winding:03d}__07_extend_side_k40_s320__L{loc}"
    folder = work / (("scored" if letter == "A" else letter) + "-" + method)
    with (folder / "scores.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 1 or rows[0]["method"] != method or rows[0]["case"] != name:
        raise ValueError(f"Expected only {name} for {method} in {folder}")
    row = rows[0]
    with np.load(folder / (name + ".npz"), allow_pickle=False) as a:
        bad, covered = a["bad"], a["covered"]
    if (any(m.dtype != bool or m.shape != (320, 320) for m in (bad, covered))
            or (~covered & ~bad).any()):
        raise ValueError(f"Invalid masks in {folder}")
    counts = {"bad": bad.sum(), "uncovered": (~covered).sum(), "distant": (bad & covered).sum()}
    for start, end in ((0, 40), (40, 80), (80, 160), (160, 240), (240, 320)):
        counts[f"errors_{start}_{end}"] = bad[:, start:end].sum()
    if any(int(row[k]) != v for k, v in counts.items()):
        raise ValueError(f"Table and masks disagree in {folder}")
    score, pct = float(row["score"]), float(row["wrong_pct"])
    if not (0 <= score <= 100 and 0 <= pct <= 100 and abs(pct - 100 * bad.mean()) <= .005001):
        raise ValueError(f"Invalid metrics in {folder}")
    return score, pct, np.where(covered, bad.astype("u1"), 2)


def compare(base, smooth):
    fixed = (base != 0) & (smooth == 0)
    harmed = (base == 0) & (smooth != 0)
    return int(fixed.sum()), int(harmed.sum()), fixed.astype("u1") + 2 * harmed.astype("u1")


def png(labels, palette):
    img = Image.frombytes("P", (320, 320), labels.tobytes())
    img.putpalette(bytes.fromhex("".join(c[1:] for c in palette)))
    stream = BytesIO()
    img.save(stream, format="PNG", bits=2, optimize=True)
    return b64encode(stream.getvalue()).decode("ascii")


def render(work, first_two=False):
    trials = TRIALS[:2] if first_two else TRIALS
    ink, muted, paper = "#142f39", "#465f6a", "#fafbf9"
    left, side, step, row = 204, 256, 278, 302
    w, h = left + 4*step + 10, 300 + len(trials)*row
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
             f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="DejaVu Sans,sans-serif">',
             '<title>PHerc. 139 • GrowPatch and two postprocessors</title>',
             '<desc>Each row uses one GrowPatch rerun. The last column marks changes in the binary '
             'reference test after smoothing. Gray means no change in pass or fail.</desc>',
             f'<rect width="{w}" height="{h}" fill="{paper}"/>']
    add = lines.append

    def text(x, y, value, sz=17, bold=False, color=ink, anchor="start"):
        add(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{700 if bold else 400}">{value}</text>')

    text(30, 43, "How smoothing changes the GrowPatch surface", 31, True)
    text(w-32, 42, "PHerc. 139" + ("   ·   A and B only" if first_two else ""), 21, True, muted, "end")
    text(30, 77, "Each row starts from one GrowPatch rerun. Each square spans 320 × 320 target cells, about 15.2 mm per side.", 19, color=muted)
    for x, color, label in zip((30, 260, 465, 745, 935, 1100), ERROR+CHANGE,
                               ("Passes mesh test", "Too far away", "Uncovered", "Unchanged", "Fixed", "Harmed")):
        add(f'<rect x="{x}" y="100" width="21" height="21" fill="{color}"/>')
        text(x+31, 117, label, 17, True)
    add('<path d="M708 94v33" stroke="#b8c6cb"/>')
    text(30, 163, "Trial", 20, True)
    for j, title in enumerate(("Unmodified", "Snap", "Smooth", "Smooth vs. original")):
        text(left + j*step + side//2, 163, title, 20, True, anchor="middle")
    for i, trial in enumerate(trials):
        letter, wind, loc = trial
        results = [read(work, trial, method) for method in METHODS]
        fixed, harmed, change = compare(results[0][2], results[2][2])
        y = 186 + i*row
        add(f'<path d="M30 {y-10}H{w-32}" stroke="#c8d5d7"/>')
        text(30, y+43, f"{letter}   w{wind:03d} L{loc}", 22, True)
        text(30, y+78, "Development" if i == 0 else "Second test" if i == 1 else "Follow-up", 17, color=muted)
        text(30, y+140, "Net errors", 17, True, muted)
        diff = harmed - fixed
        text(30, y+177, f"{abs(diff):,} " + ("fewer" if diff < 0 else "more") if diff else "No change", 23, True)
        for j, (a, b, labels) in enumerate(results + [(fixed, harmed, change)]):
            x = left + j * step
            encoded = png(labels, ERROR if j < 3 else CHANGE)
            add(f'<image x="{x}" y="{y}" width="{side}" height="{side}" '
                f'xlink:href="data:image/png;base64,{encoded}"/>')
            if j < 3:
                text(x, y+281, f"{b:.2f}% error", 16, True)
                text(x+side, y+281, f"{a:.2f} score", 16, color=muted, anchor="end")
            else:
                text(x, y+281, f"{a:,} fixed", 16, True, CHANGE[1])
                text(x+side, y+281, f"{b:,} harmed", 16, True, CHANGE[2], "end")
    text(30, h-87, "Errors include distant and uncovered cells. The benchmark score runs from 0 to 100, with higher scores better.", 17)
    text(30, h-61, "Fixed cells went from failing to passing the reference test. Harmed cells went from passing to failing. Gray includes persistent errors.", 17)
    text(30, h-35, "Trial A informed smoothing. The reference mesh cannot independently establish physical sheet identity.", 16, color=muted)
    text(30, h-12, "Vesuvius Challenge / ESRF   ·   PHerc. 139   ·   M. Nestorović benchmark   ·   GrowPatch / VC3D   ·   CC BY-NC 4.0", 14, color=muted)
    add("</svg>")
    return ("\n".join(lines)+"\n").encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--first-two", action="store_true")
    args = p.parse_args()
    data = render(args.work, args.first_two)
    with args.out.open("xb") as f:
        f.write(data)
    print(args.out, len(data), "bytes")


if __name__ == "__main__":
    main()
