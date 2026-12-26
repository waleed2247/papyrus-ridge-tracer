"""Render the paired PHerc. 139 w056 comparison. No geometry is fitted here.

python figure.py CASE_DIR CT_CACHE PINS_JSON OUT.svg LabelA A.npz LabelB B.npz \
    [LabelC C.npz] [--native-pins inset.json]

CT cache keys and SHA-256 hashes follow continuation/fetch_edges.py. Optional
native chunks 0_53_{20..22}_{32..36} go in that same cache. Render at the same
physical z in both resolutions. All windows and intensity limits are fixed.
"""
import argparse
from base64 import b64encode
import hashlib
import io
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from edge import approved, cover

NAME = "0139_w056__07_extend_side_k40_s320__L0"
DIGEST = "61f5e4a1fecb21bb76858fbba7d0a410995015a4fcb75feb438adf534557cf46"
PITCH = 9.362
# Bounds in level-0 voxel indices, exclusive upper endpoints.
FIELD = (3072, 2048, 4864, 3200)
DETAIL = (4096, 2560, 4672, 2848)


def grids(case, pairs):
    band, k, s = approved(case)
    with np.load(case / "arrays.npz", allow_pickle=False) as a:
        p, v = a["P"], a["V"]
    sha = hashlib.sha256()
    for arr in (p, v, k, s):
        sha.update(np.ascontiguousarray(arr).tobytes())
    if sha.hexdigest() != DIGEST:
        raise ValueError(f"Expected the pinned {NAME} grid")
    z = round(float(np.median(band[:, -1, 2])))
    assert z == 6792
    area = k | s

    def crop(q, valid):
        return q[area].reshape(320, 360, 3).astype(float), valid[area].reshape(320, 360)

    result = [("Reference mesh", *crop(p, v))]
    for label, path in zip(pairs[::2], pairs[1::2]):
        if not label.isprintable() or not label.strip() or len(label) > 32:
            raise ValueError("Use a short, printable method label")
        with np.load(path, allow_pickle=False) as a:
            q, ok = a["Q"], a["VQ"]
        if (q.dtype.kind != "f" or q.shape != p.shape or ok.shape != k.shape or
                ok.dtype != bool or np.any(ok & ~area) or not np.isfinite(q[ok]).all() or
                not ok[k].all() or not np.allclose(q[k], p[k], atol=1e-4, rtol=0)):
            raise ValueError(f"Invalid Q/VQ or changed approved strip in {path}")
        result.append((label, *crop(q, ok)))
    return z, result


def read_ct(cache, pins, level, lo, hi):
    """Uncompressed uint8 blocks. Unpinned space is missing, never air."""
    lo, hi = np.array(lo), np.array(hi)
    out = np.zeros(hi - lo, np.uint8)
    for pos in cover(lo, hi - 1):
        key = "_".join(map(str, (level, *pos)))
        if key not in pins:
            continue
        raw = (cache / key).read_bytes()
        if len(raw) != 128**3 or hashlib.sha256(raw).hexdigest() != pins[key]:
            raise ValueError(f"Bad CT block {key}")
        loc = np.array(pos) * 128
        a, b = np.maximum(lo, loc), np.minimum(hi, loc + 128)
        block = np.frombuffer(raw, np.uint8).reshape((128,) * 3)
        out[tuple(map(slice, a-lo, b-lo))] = block[tuple(map(slice, a-loc, b-loc))]
    return out


def samples(cache, pins, native, z, data):
    # Read past edge.volume's fitting corridor to cover the entire reference.
    # Verify every interpolated voxel's source block, including at seams.
    lz = int((z - 1.5) / 4)
    x, y, r, b = np.array(FIELD) // 4
    coords = [(q[ok, ::-1] - 1.5) / 4 for _, q, ok in data]
    points = np.vstack(coords)
    lo = np.minimum([lz, y, x], np.floor(points.min(0)).astype(int))
    hi = np.maximum([lz+2, b, r], np.floor(points.max(0)).astype(int)+2)
    if np.any(hi-lo > 700) or np.any(lo < 0):
        raise ValueError("Surface outside this CT region")
    needed = set(cover([lz, y, x], [lz+1, b-1, r-1]))
    base = np.floor(points).astype(int)
    # A 2x2x2 interpolation footprint reaches at most two chunks per axis.
    for ijk in np.ndindex(2, 2, 2):
        ids = (base + ijk) // 128
        needed.update(tuple(v) for v in np.unique(ids @ [65536, 256, 1])[:, None]
                      // [65536, 256, 1] % 256)
    missing = {"_".join(map(str, (2, *pos))) for pos in needed} - pins.keys()
    if missing:
        raise ValueError(f"Unpinned L2 CT blocks {sorted(missing)}")
    ct = read_ct(cache, pins, 2, lo, hi)
    layers = ct[lz-lo[0]:lz-lo[0]+2, y-lo[1]:b-lo[1], x-lo[2]:r-lo[2]]
    w = (z-1.5)/4-lz
    plane = (1-w)*layers[0]+w*layers[1]
    images = []
    for (_, _, ok), xyz in zip(data, coords):
        arr = np.full(ok.shape, np.nan)
        arr[ok] = map_coordinates(ct, (xyz-lo).T, order=1, output=np.float32)
        images.append(arr)
    x0, y0, x1, y1 = DETAIL
    if native is None:
        detail = plane[y0//4-y:y1//4-y, x0//4-x:x1//4-x]
    else:
        a, b = (int(z), y0, x0), (int(z)+1, y1, x1)
        keys = {"_".join(map(str, (0, *p))) for p in cover(a, np.array(b)-1)}
        if not keys <= native.keys():
            raise ValueError("Native inset requires all 15 pinned level-0 chunks")
        detail = read_ct(cache, native, 0, a, b).mean(axis=0)
    return [plane, detail, *images]


def section(q, ok, z):
    """Intersect each valid mesh triangle with z and join only adjacent edges."""
    ids = np.arange(ok.size).reshape(ok.shape)
    v = [ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]]
    triangles = np.vstack([np.stack([v[0], v[i], v[i+1]], -1).reshape(-1, 3)
                           for i in (1, 2)])
    pts = q.reshape(-1, 3)
    high = pts[:, 2] > z
    cut = high[triangles].sum(1)
    triangles = triangles[(cut > 0) & (cut < 3) & ok.ravel()[triangles].all(1)]
    lines, links = {}, {}
    for tri in triangles:
        ia, ib = [tuple(sorted((a, b))) for a, b in zip(tri, np.roll(tri, 1))
                  if high[a] != high[b]]
        for key, other in ((ia, ib), (ib, ia)):
            links.setdefault(key, []).append(other)
            a, b = pts[list(key)]
            xy = a[:2] + (z-a[2]) / (b[2]-a[2]) * (b[:2]-a[:2])
            # The outer boundary of the pixel at index 0 is at -0.5.
            lines[key] = " ".join(str(round(2*u+1)) for u in xy)
    parts = []
    # Walk open contours from their endpoints before any closed loops.
    for key in sorted(links, key=lambda k: len(links[k])):
        if key not in links:
            continue
        path = [lines[key]]
        start = key
        while key in links:
            edges = links.pop(key)
            nxt = next((k for k in edges if k in links), None)
            if nxt is None:
                if start in edges and len(path) > 2:
                    path.append(lines[start])
                break
            key = nxt
            if path[-1] != lines[key]:
                path.append(lines[key])
        parts.append("M" + " ".join(path))
    return "".join(parts)


def jpeg(arr, quality):
    # The exact same linear CT display window applies in every panel.
    pix = np.clip(15 + (arr.astype(float)-30) * 240/130, 15, 255)
    f = io.BytesIO()
    image = Image.fromarray(np.nan_to_num(pix).astype("u1"))
    # Downsample once for print, leaving vector overlays uncompressed.
    if image.width > 396:
        image = image.resize((392, int(392*image.height/image.width)), Image.Resampling.LANCZOS)
    elif image.width == 360:
        image = image.resize((324, 288), Image.Resampling.LANCZOS)
    image.save(f, format="JPEG", quality=quality, optimize=True)
    return b64encode(f.getvalue()).decode("ascii")


def render(data, z, images, paths, native, quality):
    panel, pad, gap = 396, 32, 18
    width = pad*2 + len(data)*(panel+gap) - gap
    height = 1103
    dark, light = "#132930", "#465e67"
    aqua, orange = "#4ce8df", "#ff9c46"
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           f'font-family="DejaVu Sans,sans-serif" fill="{dark}">',
           '<title>PHerc. 139, w056 L0. CT on the mesh and in the same two XY windows.</title>',
           f'<rect width="{width}" height="{height}" fill="#f7f8f6"/>', '<defs>']
    add = svg.append
    for i, image in enumerate(images):
        w, h = panel, panel*image.shape[0]/image.shape[1]
        add(f'<image id="i{i}" width="{w}" height="{h}" '
            f'xlink:href="data:image/jpeg;base64,{jpeg(image, quality)}"/>')
    for i, path in enumerate(paths):
        add(f'<path id="s{i}" d="{path}" fill="none"/>')
    for j, (u, v, r, b) in enumerate((FIELD, DETAIL)):
        add(f'<clipPath id="clip{j}"><rect width="{panel}" height="{panel*(b-v)/(r-u)}"/></clipPath>')
    add('</defs>')

    def label(x, y, msg, size=16, color=dark, bold=False, anchor="start"):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{700 if bold else 400}">{escape(msg)}</text>')

    label(pad, 42, "PHerc. 139   /   One 15.2 mm extension", 30, bold=True)
    label(width-pad, 40, "w056   ·   location 0", 19, light, True, "end")
    label(pad, 75, "CT sampled on each surface   ·   The 1.9 mm strip left of the dashed line was supplied. Black marks missing cells.", 17, light)
    label(pad, 519, f"Common XY section   /   z = {z:g} voxels", 20, bold=True)
    for j, (color, txt) in enumerate(((aqua, "Reference"), (orange, "Prediction"))):
        x = width-pad-323+j*165
        add(f'<rect x="{x}" y="498" width="34" height="24" fill="{dark}"/>'
            f'<path d="M{x+4} 510h26" stroke="{color}" stroke-width="4"/>')
        label(x+44, 516, txt, 16, bold=True)
    detail = "native CT, slice 6792" if native else "level 2 CT"
    label(pad, 826, f"Boxed detail   /   {detail}", 20, bold=True)
    for i, (name, q, ok) in enumerate(data):
        x = pad+i*(panel+gap)
        label(x, 112, name, min(21, int(584/len(name))), bold=True)
        add(f'<use xlink:href="#i{i+2}" x="{x}" y="125"/>')
        for color, stroke in ((dark, 3), ("#ffffff", 1.6)):
            add(f'<path d="M{x+44} 125v352" stroke="{color}" stroke-width="{stroke}" stroke-dasharray="7 5"/>')
        for j, (box, y) in enumerate(((FIELD, 538), (DETAIL, 845))):
            u, v, r, b = box
            scale = panel/(r-u)
            h = (b-v)*scale
            add(f'<g transform="translate({x} {y})" clip-path="url(#clip{j})">'
                f'<use xlink:href="#i{j}"/><g transform="scale({scale/2}) translate({-u*2} {-v*2})" '
                'stroke-linecap="round" stroke-linejoin="round">')
            layers = [(0, "#142021", 4.2), (0, aqua, 2.9)]
            if i:
                layers.append((i, orange, 1.45 if not j else 1.7))
            for idx, col, weight in layers:
                add(f'<use xlink:href="#s{idx}" stroke="{col}" stroke-width="{weight*2/scale:.3f}"/>')
            add('</g>')
            if j == 0:
                x0, y0, x1, y1 = DETAIL
                add(f'<rect x="{(x0-u)*scale}" y="{(y0-v)*scale}" width="{(x1-x0)*scale}" '
                    f'height="{(y1-y0)*scale}" fill="none" stroke="white" stroke-width="1.2" stroke-dasharray="6 4"/>')
            bar = scale*1000/PITCH
            add(f'<rect x="8" y="{h-30}" width="{bar+62}" height="23" fill="#132930" opacity=".86"/>'
                f'<path d="M15 {h-18}h{bar:.3f}" stroke="white" stroke-width="3"/>')
            label(22+bar, h-13, "1 mm", 13, "white")
            add('</g>')
    label(pad, 1069, "XY intersections use valid mesh triangles. CT is level 2 (37.45 µm) except where stated. Brightness alone cannot establish sheet identity.", 15, light)
    label(pad, 1092, "CT and reference mesh · Vesuvius Challenge / ESRF   ·   scan 20250728140407   ·   M. Nestorović benchmark   ·   CC BY-NC 4.0", 14, light)
    add('</svg>')
    return "\n".join(svg) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("case", "cache", "pins", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("pairs", nargs="+")
    parser.add_argument("--native-pins", type=Path)
    args = parser.parse_args()
    if len(args.pairs) not in (4, 6):
        parser.error("Supply two or three label / prediction pairs")
    z, data = grids(args.case, args.pairs)
    native = json.loads(args.native_pins.read_text()) if args.native_pins else None
    images = samples(args.cache, json.loads(args.pins.read_text()), native, z, data)
    paths = [section(q, ok, z) for _, q, ok in data]
    for quality in (84, 80, 76, 72, 68, 64, 60, 55, 50, 45, 40, 35, 30, 25):
        svg = render(data, z, images, paths, native is not None, quality).encode()
        if len(svg) < 233000:
            with args.out.open("xb") as f:
                f.write(svg)
            print(f"{args.out}   {len(svg)} bytes   JPEG {quality}   z {z}   native {native is not None}")
            return
    raise ValueError("Figure too large")


if __name__ == "__main__":
    main()
