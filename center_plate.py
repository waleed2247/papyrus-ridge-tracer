"""Two score changes in CT-ranked review paths. Recreate from the repository root."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates

sys.path.insert(0, str(Path(__file__).resolve().parent / "review"))
from center_inputs import INDEX, ROOT, prepare, verify
from evaluate import reference, matches, load_fiber_target
from fetch_ct import load_ct

# Two post hoc illustrations from the held-out CT top ten. Node indices are zero-based.
CASES = [("s5_13497_01497_02497_256", 310, 0, (0, 1)),
         ("s3_04494_00994_01494_512", 1418, 3, (1, 0))]
W, H, SCALE = 396, 238, 34
INK, PAPER = "#18384a", "#f7f6f1"
BEFORE, AFTER, ANNOTATION = "#49e6d8", "#ffbf30", "#ff8ac4"


def unit(v):
    size = np.linalg.norm(v)
    if size < 1e-8:
        raise ValueError("degenerate section")
    return v / size


def measured(args, case):
    name, sid, j, expected = case
    ranked = json.loads((ROOT / "scores/profiles.json").read_text())
    order = ranked[name]["methods"]["ct"]["order"][:10]
    if sid not in order or INDEX[name]["split"] != "held_out":
        raise ValueError("unexpected CT queue or split")
    cube, seeds, choices = prepare(name, args.gt, args.ct, args.nml_dir)
    seed = seeds.fibers[sid - 1]
    verify(cube / "skeleton.npz", INDEX[name]["inputs"]["skeleton.npz"])
    gt, mask, _ = load_fiber_target(cube)
    tree, ids = reference(gt, mask.shape)
    paths = [choices[sid][m] for m in ("original", "combined")]
    checks = tuple(matches(tree, ids, replace(seed, coords=p))["both90_at2"] for p in paths)
    nodes = np.array([p[j] for p in paths])
    distances, indices = tree.query(nodes, k=2)
    if (checks != expected or tuple(distances[:, 0] <= 2) != expected
            or indices[0, 0] != indices[1, 0] or (np.diff(distances, axis=1) < 1e-9).any()):
        raise ValueError("unexpected support or nearest reference sample")
    ident = gt.fibers[ids[indices[0, 0]]].id
    target = tree.data[indices[0, 0]]
    print(name, sid, j, ident, nodes.tolist(), target.tolist(), distances[:, 0].tolist())
    return nodes, target, ident, order.index(sid) + 1


def section(volume, nodes, target):
    # The plane contains both measured nodes and their shared hand-trace sample.
    # For the S5 boundary point place the acquisition edge vertically on the left.
    p, q = nodes
    normal = unit(np.cross(q - p, target - p))
    if p[2] == 0:
        horizontal = unit([0., 0., 1.] - normal * normal[2])
        vertical = unit(np.cross(normal, horizontal))
        center = p + 4 * horizontal + .5 * (target - p)
    else:
        horizontal = unit(target - p)
        vertical = unit(np.cross(normal, horizontal))
        center = .5 * (p + target)
    frame = np.stack([horizontal, vertical])
    y, x = np.indices((H, W))
    coords = (center[:, None, None] + horizontal[:, None, None] * ((x - W/2)/SCALE)
              + vertical[:, None, None] * ((y - H/2)/SCALE))
    samples = map_coordinates(volume, coords, order=1, output=float, mode="constant", cval=np.nan)
    inside = np.isfinite(samples)
    low, high = np.percentile(samples[inside], [1, 99])
    tone = np.where(inside, np.clip((samples - low)/(high - low), 0, 1), 0)
    pixels = np.repeat((tone * 221 + 12).astype("u1")[:, :, None], 3, axis=2)
    pixels[~inside] = [29, 45, 56]
    pixels[(~inside) & ((x+y) % 12 == 0)] = [65, 82, 92]
    places = (np.vstack((nodes, target)) - center) @ frame.T
    if not np.allclose(np.linalg.norm(places[:2] - places[2], axis=1),
                       np.linalg.norm(nodes - target, axis=1)):
        raise ValueError("off-plane point")
    return Image.fromarray(pixels), places * SCALE + [W/2, H/2]


def label(draw, xy, value, size=18, bold=False, color=INK):
    face = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    draw.text(xy, value, font=ImageFont.truetype(face, size), fill=color)


def marked(image, point, target, color):
    result = image.copy()
    draw = ImageDraw.Draw(result)
    x, y = target
    r = SCALE * 2
    for width, pen in ((4, INK), (2, ANNOTATION)):
        draw.ellipse((x-r, y-r, x+r, y+r), outline=pen, width=width)
        draw.line((x-9, y, x+9, y), fill=pen, width=width+2)
        draw.line((x, y-9, x, y+9), fill=pen, width=width+2)
    a, b = point
    draw.ellipse((a-7, b-7, a+7, b+7), fill=color, outline=INK, width=2)
    draw.line((W-60, H-18, W-60+SCALE, H-18), fill=INK, width=6)
    draw.line((W-60, H-18, W-60+SCALE, H-18), fill="white", width=3)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("gt", "ct", "nml-dir", "out"):
        parser.add_argument("--" + arg, type=Path, required=(arg != "nml-dir"))
    args = parser.parse_args()
    canvas = Image.new("RGB", (1152, 787), PAPER)
    draw = ImageDraw.Draw(canvas)
    label(draw, (30, 16), "When a subvoxel shift changes the verdict", 32, True)
    label(draw, (30, 65), "Pink cross = sampled hand trace     •     Circle = 2 voxels     •     White bar = 1 voxel (7.91 µm)", 19)
    for x, color, title in [(310, BEFORE, "Original node"), (724, AFTER, "Proposed node")]:
        draw.ellipse((x, 110, x+16, 126), fill=color, outline=INK, width=2)
        label(draw, (x+27, 104), title, 21, True)
    for i, case in enumerate(CASES):
        name, sid, j, expected = case
        nodes, target, ident, rank = measured(args, case)
        image, xy = section(load_ct(args.ct, name), nodes, target)
        y = 145 + 301*i
        label(draw, (30, y+6), "Match gained" if expected[1] else "Match lost",
              26, True, "#126455" if expected[1] else "#9b4127")
        label(draw, (30, y+54), f"Scroll {name[1]}   /   CT rank {rank}", 19, True)
        label(draw, (30, y+91), f"Seed {sid}   ·   Node {j+1}", 19)
        label(draw, (30, y+126), f"Hand trace {ident}", 19)
        label(draw, (30, y+175), f"Shift   {np.linalg.norm(nodes[1] - nodes[0]):.3f} voxels", 19, True)
        label(draw, (30, y+210), "Whole path   " + ("fail → pass" if expected[1] else "pass → fail"), 18)
        for j, x in enumerate((310, 724)):
            canvas.paste(marked(image, xy[j], xy[2], (BEFORE, AFTER)[j]), (x, y))
            distance = np.linalg.norm(nodes[j] - target)
            label(draw, (x, y+H+8), f"{distance:.3f} voxels from hand trace", 18, True)
    label(draw, (30, 747), "Oblique CT sections at true scale. Hatching marks the cube boundary. Two selected examples.", 18)
    with args.out.open("xb") as stream:
        canvas.save(stream, format="PNG", optimize=True)


if __name__ == "__main__":
    main()
