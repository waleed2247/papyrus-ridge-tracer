"""Render a PHerc. 139 CT discussion card without score, reference continuation or method labels."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import split_view as view

# Index order in split_view.grids is reference, raw, smooth, local.
ORDER = ((2, 3), (3, 2))


def render(work, pred, cache, out, offline=False, font_dir=None):
    pins = json.loads((view.HERE / "split-ct.json").read_text())
    view.stage(cache, pins["ct"], offline)
    im = Image.new("RGB", (1600, 1510), "white")
    draw = ImageDraw.Draw(im)

    def text(x, y, s, size=27, bold=False, fill=view.INK):
        name = "DejaVuSans" + ("-Bold" if bold else "") + ".ttf"
        font = ImageFont.truetype(str(font_dir / name) if font_dir else name, size)
        if draw.textbbox((x, y), s, font=font, anchor="lt")[2] > im.width - 18:
            raise ValueError("text exceeds card bounds")
        draw.text((x, y), s, font=font, anchor="lt", fill=fill)

    text(36, 30, "Which line would you keep?", 48, True)
    text(38, 103, "Follow the white line to the dot. Which cyan line stays on that sheet?", 34)
    text(38, 160, "For each row, pick A, B, both, neither or unsure.", 31, True, view.TEAL)
    xs = (36, 552, 1068)
    for x, label in zip(xs, ("CT alone", "A", "B")):
        text(x, 230, label, 32, True)
    for i, case in enumerate(view.CASES):
        center, meshes = view.grids(work, pred, case, pins["xyz"])
        base = view.crop(cache, center, pins["ct"])
        # Only the common checked strip reaches the overlay renderer.
        # Its last column alone contains no triangles beyond the join.
        strip = meshes[0][:, :40]
        y = 280 + i * 564
        for x, arm in zip(xs, (None, *ORDER[i])):
            surface = None if arm is None else meshes[arm]
            im.paste(view.panel(base, center, strip, surface), (x, y))
        text(37, y + 509, f"Row {i+1}    /    w{case[1]:03d}    ·    z = {center[2]}", 28, True)
        text(552, y + 509, "PHerc. 139    ·    Native XY    ·    9.362 µm voxels", 25, fill=view.GRAY)
        width = round(500 / view.PITCH * view.ZOOM)
        draw.line((1250, y+521, 1250+width-1, y+521), fill=view.INK, width=6)
        text(1430, y + 509, "0.5 mm", 25)
    draw.line((36, 1403, 1563, 1403), fill="#bfd1ce", width=3)
    text(36, 1424, "Scan 20250728140407   ·   ESRF   ·   G. Angelotti et al.   ·   Vesuvius Challenge   ·   scrollprize.org/data", 24, fill=view.GRAY)
    text(36, 1463, "CC BY-NC 4.0   ·   CT crops with mesh overlays   ·   Two selected cases for discussion, one slice each", 24, fill=view.GRAY)
    with out.open("xb") as f:
        im.save(f, format="PNG")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "pred", "cache", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--offline", action="store_true")
    p.add_argument("--font-dir", type=Path)
    render(**vars(p.parse_args()))
