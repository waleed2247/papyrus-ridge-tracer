"""Recreate the two largest opposing jump changes in the Scroll 5 CT-ranked strip set."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates

from mesh import Surface, measure
from track import STEPS, unwrap

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_ct import load_ct

CUBES = ("s5_06994_00994_04994_512", "s5_07994_01994_05494_512")
MODES = ("ct_only", "straight", "refined")
INK, PAPER, MUTED = "#17374a", "#f8f7f2", "#516976"
TARGET, OTHER, FIT, ERROR = "#40eddb", "#ff95d2", "#ffd044", "#be4334"
SCALE, HIGH, LOW = 8, 11, -26
W, H = SCALE * 50, SCALE * (HIGH - LOW)
COLS = (232, 648, 1064)


def select(runs):
    groups = [[], []]
    for cube in CUBES:
        data = json.loads((runs / (cube+".json")).read_text())
        if data["name"] != cube:
            raise ValueError("strip metadata does not match cube")
        for row in data["tasks"]:
            rank = row["rank"]["ct"]
            if rank is None or not 1 <= rank <= 50:
                continue
            metrics = row["metrics"]
            before, after = metrics["ct_only"]["jump"], metrics["refined"]["jump"]
            if before != after:
                key = (-metrics["refined" if after else "ct_only"]["run"], rank,
                       cube, row["seed"], -row["direction"])
                groups[after].append((key, cube, row, data["mesh_sha256"]))
    if not all(groups):
        raise ValueError("expected both jump changes")
    return [min(group, key=lambda v: v[0])[1:] for group in groups]


def section(ct, start, frame):
    # Single center plane with equal depth and forward scales. Positive depth is up.
    y, x = np.indices((H, W), dtype=float)
    plane = (start + (x/SCALE - 1)[..., None]*frame[0] + (HIGH - y/SCALE)[..., None]*frame[2])
    values = map_coordinates(ct, np.moveaxis(plane, -1, 0), order=1, output=float,
                             prefilter=False, mode="constant", cval=np.nan)
    if not np.isfinite(values).all():
        raise ValueError("illustration extends outside CT")
    lo, hi = np.percentile(values, [1, 99])
    return Image.fromarray((12 + 207*np.clip((values-lo)/(hi-lo), 0, 1)).astype("u1")).convert("RGB")


def check(args, cube, row, digest):
    source = args.runs / f"{cube}_{row['seed']}_{row['direction']}.npz"
    with np.load(source, allow_pickle=False) as data:
        start, frame = data["start"], data["frame"]
        target, other, visible = data["target"], data["competing"], data["visible"]
        ct = load_ct(args.ct, cube)
        with np.load(args.mesh / (cube+".npz"), allow_pickle=False) as mesh:
            t, ids, origin = (mesh[k] for k in ("triangles_zyx", "winding", "origin_zyx"))
        h = hashlib.sha256()
        for a in (t, ids, origin):
            h.update(np.ascontiguousarray(a).tobytes())
        if h.hexdigest() != digest or not np.array_equal(origin, data["origin_zyx"]):
            raise ValueError("mesh identity or origin mismatch")
        sheet = row["sheet"]
        truth = Surface(t, ids).scan(start, frame, sheet)
        if truth is None or not all(np.allclose(a, b) for a, b in zip(truth, (target, other, visible))):
            raise ValueError("reference does not match saved rays")
        if not visible.all():
            raise ValueError("expected 49 assessable positions")
        nearest = other[np.argmin(abs(other-target), axis=0), STEPS]
        # Identify a single competing grid for the whole displayed trajectory.
        matching = []
        for ident in np.unique(ids):
            if ident == sheet:
                continue
            use = (ids == sheet) | (ids == ident)
            pair = Surface(t[use], ids[use]).scan(start, frame, sheet)
            if pair is not None and np.all(np.min(abs(pair[1]-nearest), axis=0) < 1e-5):
                matching.append(int(ident))
        if len(matching) != 1:
            raise ValueError("ambiguous competing surface")
        paths = []
        for mode in MODES:
            i = data["modes"].tolist().index(mode)
            y = data["heights"][i]
            coords, pixels = unwrap(ct, start, frame, y)
            if (not np.allclose(coords, data["coords_zyx"][i]) or not np.allclose(pixels, data["flat"][i])
                    or measure(y, *truth) != row["metrics"][mode]):
                raise ValueError("saved path or metrics mismatch")
            gap = np.min(abs(other-y), axis=0)
            wrong = visible & (gap + 2 <= abs(y-target)) & (gap <= 7)
            if not np.all((y >= LOW) & (y <= HIGH)):
                raise ValueError("path leaves the panel")
            paths.append((y, wrong))
        return section(ct, start, frame), target, nearest, matching[0], paths


def label(draw, x, y, value, size=19, bold=False, fill=INK):
    font = ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    draw.text((x, y), value, font=font, fill=fill)


def panel(image, target, neighbor, fitted):
    m = 3
    overlay = Image.new("RGBA", (W*m, H*m))
    draw = ImageDraw.Draw(overlay)
    for y, color, width in [(target, TARGET, 5), (neighbor, OTHER, 4), (fitted, FIT, 3)]:
        points = list(zip((STEPS+1)*m*SCALE, (HIGH-y)*m*SCALE))
        for delta, ink in [(2, "#172735"), (0, color)]:
            draw.line(points, fill=ink, width=(width+delta)*m, joint="curve")
    for heights, x in [(fitted, 0), (fitted, 48)]:
        cx, cy = (x+1)*SCALE*m, (HIGH-heights[x])*SCALE*m
        draw.ellipse((cx-5*m, cy-5*m, cx+5*m, cy+5*m), fill=FIT, outline=INK, width=2*m)
    overlay = overlay.resize((W, H), Image.Resampling.LANCZOS)
    return Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")


def figure(args):
    canvas = Image.new("RGB", (1496, 1006), PAPER)
    pen = ImageDraw.Draw(canvas)
    label(pen, 28, 17, "Following one sheet through a scroll", 36, True)
    label(pen, 28, 73, "Scroll 5   /   Real CT sections", 19, True)
    for x, color, text in [(372, TARGET, "Starting sheet"), (623, OTHER, "Competing sheet"),
                           (884, FIT, "Fitted path"), (1084, ERROR, "Wrong-sheet positions")]:
        pen.line((x, 85, x+32, 85), fill=INK, width=9)
        pen.line((x, 85, x+32, 85), fill=color, width=6)
        label(pen, x+46, 73, text, 19)
    for x, desc in zip(COLS, ("CT only", "CT + straight prior", "CT + refined fiber cue")):
        label(pen, x, 120, desc, 22, True)
    for i, (cube, row, digest) in enumerate(select(args.runs)):
        image, target, nearest, ident, paths = check(args, cube, row, digest)
        print(cube, row["seed"], row["direction"], row["sheet"], ident)
        y = 164 + 381*i
        label(pen, 28, y+3, "Jump avoided" if i == 0 else "Jump induced", 23, True,
              "#156257" if i == 0 else "#a03829")
        label(pen, 28, y+56, f"Seed {row['seed']}", 21, True)
        label(pen, 28, y+90, f"CT rank {row['rank']['ct']}  ·  {row['direction']:+d}", 18)
        label(pen, 28, y+144, f"Start   w{row['sheet']:03d}", 19)
        label(pen, 28, y+176, f"Other  w{ident:03d}", 19)
        pen.line((29, y+245, 29+10*SCALE, y+245), fill=INK, width=4)
        label(pen, 28, y+257, "10 voxels", 17, False, MUTED)
        for x, name, (fit, wrong) in zip(COLS, MODES, paths):
            canvas.paste(panel(image, target, nearest, fit), (x, y))
            for j, error in enumerate(wrong):
                a = x + SCALE*j + SCALE//2
                pen.rectangle((a, y+H+5, a+SCALE-1, y+H+13), fill=ERROR if error else "#d7dfdf")
            v = row["metrics"][name]
            label(pen, x, y+H+23, f"Run  {v['run']} / 49", 19, True, ERROR if v["jump"] else INK)
            label(pen, x+183, y+H+23, f"Mean error  {v['mae']:.2f} vx", 18)
    pen.line((28, 925, 1464, 925), fill="#c8d3d2", width=2)
    label(pen, 28, 945, "A jump requires 8 consecutive wrong-sheet positions. Both rows run left to right for 48 voxels at 7.91 µm per voxel.", 20)
    with args.out.open("xb") as f:
        canvas.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(f, format="PNG", optimize=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "ct", "mesh", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    figure(p.parse_args())
