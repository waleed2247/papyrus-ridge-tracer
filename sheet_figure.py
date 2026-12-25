"""Replay two fixed synthetic scenes and map every wrong-sheet vertex."""
import argparse
from pathlib import Path
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sheet_test import X, Y, Z, phantom, solve, queues, cue, assess
from sheet_report import score, read, wrong

INK, PAPER = "#18384a", "#f7f6f1"
W, H = 284, 146
COLUMNS = {"unassisted": "No cues", "geometry": "Geometry", "mask": "Mask only", "ct": "Mask + CT"}


def figure(runs, out):
    rows = read(runs)
    image = Image.new("RGB", (1520, 1413), PAPER)
    d = ImageDraw.Draw(image)

    def label(x, y, message, size=21, bold=False):
        font = ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf", size)
        d.text((x, y), message, fill=INK, font=font)

    label(28, 15, "PAPYRUS RIDGE    /    SYNTHETIC SHEET TRACKING", 20, True)
    label(978, 15, "Seed 6101    ·    Six slots    ·    50% switched joins", 20)
    for i, text in enumerate(["Scan section", *COLUMNS.values()]):
        label(22+298*i, 54, text, 25, True)
    settings = [(fold, c) for c in [0, 12, 18] for fold in [False, True]]
    for row, (fold, contrast) in enumerate(settings):
        case = (6101, fold, contrast, .5)
        ref = next(r for r in rows if tuple(r[k] for k in ("seed","fold","contrast","bad")) == case)
        ct, mask, start, ground = phantom(*case)
        with tempfile.TemporaryDirectory() as tmp:
            paths, orders = queues(ct, mask, tmp)
        if orders != ref["orders"]:
            raise ValueError("queue replay mismatch")
        reward = np.mean([ct[np.ix_(Z, Y+dy, X)].transpose(1,2,0) for dy in (-1,0,1)], axis=0)
        y0 = 104 + row*202
        section = ct[Z[0]:Z[-1]+1, Y[7], X[0]:X[-1]+1].astype(float)
        tile = Image.fromarray(np.clip((section-26)*1.7, 0, 255).astype("u1")).resize((W,H))
        image.paste(tile, (22, y0))
        # Indicate the anchored target at the supplied left boundary only.
        yc = y0 + int((start[7] - Z[0] + .5)*H / len(Z))
        d.polygon([(21,yc-7),(34,yc),(21,yc+7)], fill="#f8c356")
        kind = "Pinched" if fold else "Parallel"
        label(22, y0+H+7, f"{kind}  ·  Contrast {contrast}", 20, True)
        for col, key in enumerate(COLUMNS, 1):
            bonus = 0
            if key != "unassisted":
                bonus, used = cue(paths, orders[key][:6], start, reward, key)
            estimate = solve(reward + bonus, start-Z[0])
            stat = assess(estimate, ground)
            recorded = score(ref, key, 6)
            if not all(recorded[k] == v for k,v in stat.items()):
                raise ValueError("mesh replay mismatch")
            error = abs(Z[estimate]-ground[0]) > abs(Z[estimate]-ground[1])
            # Show estimated depth within each class instead of flat-color panels.
            colors = np.array([[44, 120, 137], [255, 179, 86]], dtype=float)
            scale = .70 + np.clip((Z[estimate]-59)/26, 0, 1)*.30
            rgb = (scale[...,None]*colors[error.astype(int)]).astype("u1")
            tile = Image.fromarray(rgb).resize((W,H), Image.Resampling.NEAREST)
            x0 = 22+298*col
            image.paste(tile, (x0, y0))
            label(x0, y0+H+7, f"{wrong(stat):.1f}% wrong sheet", 20)

    d.line((22, 1316,1498,1316), fill="#bbc7c6", width=2)
    label(22, 1332, "The first column shows a synthetic XZ slice at Y = 64. The triangle marks the starting depth. Maps show each 16 × 65 mesh in YX.", 21)
    label(22, 1367, "Orange marks vertices nearer the neighboring sheet. Teal marks the target side of the midpoint. Lighter colors indicate larger Z.", 21)
    image.save(out, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("out", type=Path)
    figure(**vars(parser.parse_args()))
