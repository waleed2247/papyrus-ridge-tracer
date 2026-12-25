"""Render two fixed oblique views of verified inputs and Repair outputs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates

from fetch_ct import load_ct
from portable.ridge.trace import load_mask

# Cube, center in local ZYX, horizontal unit vector (major axis of added
# voxels), selected ScrollGT fiber IDs. No runtime example search.
CASES = [
    ("s3_00994_01994_00494_512", [82.5341593, 351.9870698, 62.5187027],
     [0.04675077, 0.85956819, 0.50887806], [442]),
    ("s1_00497_02497_02997_256", [192.1058909, 38.6007881, 58.8977526],
     [-0.43910793, -0.68989480, -0.57552531], [66, 59]),
]
W, H, SCALE = 378, 238, 7
DEPTH = 4
PAPER, INK = "#f7f6f1", "#18384a"
MASK, ADD = (71, 218, 200), (255, 190, 45)
REF = ["#ff92cb", "#b6c8ff"]


def load_data(ct_dir, gt, runs, cube):
    entry = json.loads(Path(__file__).with_name("manifest.json").read_text())["cubes"][cube]
    data = gt / "data" / ("fibers_" + cube)
    for name in ("mask.npz", "skeleton.npz"):
        with (data / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != entry["inputs"][name]:
                raise ValueError(f"{cube} {name} mismatch")
    path = runs / cube / "added.npz"
    with np.load(path) as f:
        if hashlib.sha256(f["packed"]).hexdigest() != entry["outputs"]["repair"]["packed_sha256"]:
            raise ValueError(f"{cube} added voxels mismatch")
    ct = load_ct(ct_dir, cube)
    mask = load_mask(data / "mask.npz")
    added = load_mask(path)
    if ct.shape != mask.shape or mask.shape != added.shape or (mask & added).any():
        raise ValueError("bad shapes or overlapping masks")
    return ct, mask, added, data / "skeleton.npz"


def frame(horizontal):
    x = np.asarray(horizontal) / np.linalg.norm(horizontal)
    z = np.cross(x, [0., 1., 0.])
    z /= np.linalg.norm(z)
    return np.array([x, np.cross(z, x), z])


def sample(arrays, center, basis):
    y, x = np.indices((H, W)) + 0.5
    plane = (np.array(center)[:, None, None]
             + (x - W / 2) / SCALE * basis[0, :, None, None]
             + (y - H / 2) / SCALE * basis[1, :, None, None])
    ct, mask, added = arrays
    gray = np.zeros((H, W), np.float32)
    original = np.zeros((H, W), np.float32)
    inferred = np.zeros_like(original)
    for depth in range(-DEPTH, DEPTH + 1):
        coords = plane + depth * basis[2, :, None, None]
        for coord, n in zip(coords, ct.shape):
            if coord.min() < 0 or coord.max() > n - 1:
                raise ValueError("out-of-bounds slab")
        gray += map_coordinates(ct, coords, output=np.float32, order=1)
        original += map_coordinates(mask, coords, output=np.float32, order=1)
        inferred += map_coordinates(added, coords, output=np.float32, order=1)
    gray /= 2 * DEPTH + 1
    low, high = np.percentile(gray, (1, 99))
    gray = np.clip((gray - low) / (high - low), 0, 1)
    return gray, original, inferred


def draw_edges(img, path, ids, center, basis):
    with np.load(path) as f:
        tags = np.repeat(f["fiber_ids"], np.diff(f["edge_offsets"]))
        edges = f["edges"]
        points = (f["coords"].astype(float) - center) @ basis.T
    # Clip actual 3D edges at the two depth boundaries, then project.
    draw = ImageDraw.Draw(img)
    spans = []
    for ident, color in zip(ids, REF):
        for a, b in points[edges[tags == ident]]:
            if min(a[2], b[2]) > DEPTH or max(a[2], b[2]) < -DEPTH:
                continue
            if a[2] != b[2]:
                ends = np.clip(np.sort((np.array([-DEPTH, DEPTH]) - a[2]) / (b[2] - a[2])), 0, 1)
                a, b = a + ends[:, None] * (b - a)
            xy = np.array([a[:2], b[:2]]) * SCALE + [W / 2, H / 2]
            spans.append((tuple(xy.ravel()), color))
    for width in (7, 4):
        for coords, color in spans:
            draw.line(coords, fill=INK if width == 7 else color, width=width)


def font(size, bold=False):
    return ImageFont.truetype("DejaVuSans" + ("-Bold" if bold else "") + ".ttf", size)


def check_center(cube, center, path, added, ids):
    # Independent of display projection. Use all reference segments.
    point = np.rint(center).astype(int)
    if not added[tuple(point)]:
        raise ValueError("selected center is not an inferred voxel")
    with np.load(path) as f:
        tags = np.repeat(f["fiber_ids"], np.diff(f["edge_offsets"]))
        a, b = f["coords"].astype(float)[f["edges"]].transpose(1, 0, 2)
    v = b - a
    denom = np.sum(v * v, axis=1)
    t = np.sum(v * (point - a), axis=1) / np.maximum(denom, 1e-20)
    distance = np.linalg.norm(point - a - np.clip(t, 0, 1)[:, None] * v, axis=1)
    index = distance.argmin()
    if tags[index] not in ids:
        raise ValueError("reference trace missing from display")
    print(f"{cube} ZYX {point.tolist()} nearest fiber {tags[index]} "
          f"at {distance[index]:.3f} voxels")


def panels(case, args):
    cube, center, horizontal, ids = case
    basis = frame(horizontal)
    ct, mask, added, skeleton = load_data(args.ct, args.gt, args.runs, cube)
    check_center(cube, center, skeleton, added, ids)
    gray, original, inferred = sample((ct, mask, added), center, basis)
    rgb = np.repeat(gray[:, :, None], 3, axis=2)
    raw = Image.fromarray((rgb * 255).astype(np.uint8))
    d = ImageDraw.Draw(raw)
    d.rectangle((0, H - 31, 139, H), fill=INK)
    d.line((12, H - 15, 81, H - 15), fill="white", width=4)
    d.text((89, H - 26), "10 vx", font=font(16), fill="white")
    base = rgb * 140 + [8, 16, 20]
    weight = np.sqrt(original[:, :, None] / (2 * DEPTH + 1)) * .85
    base = (1 - weight) * base + weight * np.array(MASK)
    input_img = Image.fromarray(base.astype(np.uint8))
    weight = np.minimum(1, inferred[:, :, None] / 4) ** .5 * .95
    base = (1 - weight) * base + weight * np.array(ADD)
    result = Image.fromarray(base.astype(np.uint8))
    ref = result.copy()
    draw_edges(ref, skeleton, ids, center, basis)
    return raw, input_img, result, ref


def main(args):
    img = Image.new("RGB", (1608, 784), PAPER)
    d = ImageDraw.Draw(img)

    def label(x, y, text, size=21, bold=False):
        d.text((x, y), text, fill=INK, font=font(size, bold))

    label(30, 19, "PAPYRUS RIDGE    /    REPAIR", 19, True)
    label(1092, 16, "Oblique CT slabs   •   54 × 34 voxels per panel", 21)
    for i, name in enumerate(["CT mean", "Input mask", "Added voxels", "Selected expert traces"]):
        x = 30 + 390 * i
        if i in (1, 2):
            d.rectangle((x, 65, x + 21, 86), fill=MASK if i == 1 else ADD)
            x += 32
        label(x, 56, name, 26, True)
    for row, case in enumerate(CASES):
        y = 106 + 309 * row
        for col, panel in enumerate(panels(case, args)):
            img.paste(panel, (30 + 390 * col, y))
        if row == 0:
            label(30, y + H + 14, "Scroll 3    /    Supported", 22, True)
            label(360, y + H + 14, "A single annotated fiber follows the proposed bridge across the gap.", 22)
        else:
            label(30, y + H + 14, "Scroll 1    /    Mismatch", 22, True)
            label(360, y + H + 14, "The proposed bridge passes between two distinct annotated fibers.", 22)
        for i, ident in enumerate(case[-1]):
            x = 1345 + 119 * i
            d.line((x, y + H + 29, x + 26, y + H + 29), fill=INK, width=8)
            d.line((x, y + H + 29, x + 26, y + H + 29), fill=REF[i], width=5)
            label(x + 36, y + H + 14, str(ident), 22, True)
    d.line((30, 721, 1578, 721), fill="#bbc7c6", width=2)
    label(30, 738, "Each row projects nine depth samples. More opaque colors show greater occupancy. Projected overlaps can occur at different depths.", 21)
    img.save(args.out, optimize=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ct", type=Path, default=Path("ct"))
    p.add_argument("--gt", type=Path, required=True)
    p.add_argument("--runs", type=Path, default=Path("runs"))
    p.add_argument("--out", type=Path, default=Path("compare_ct.png"))
    main(p.parse_args())
