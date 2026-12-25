"""Render matched 224² surface textures and true XY sections for two Scroll 5 trials."""
import argparse
from fractions import Fraction
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_ct import CUBES, load_ct

PAPER, INK, MUTED = "#f7f6f1", "#17374a", "#496274"
TARGET, COMPETITOR, FIT = "#33ecd8", "#ff99d0", "#ffcc3b"
HIT = "#bd412e"
N, WIDTH = 224, 336
S = WIDTH / N
COLS = (176, 536, 896)
METHODS = ("ct_only", "straight", "refined")


def text(draw, xy, value, size=18, bold=False, color=INK):
    face = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    draw.text(xy, value, font=ImageFont.truetype(face, size), fill=color)


def stroke(draw, x, y, color, width=40):
    draw.line((x, y, x+width, y), fill=INK, width=8)
    draw.line((x, y, x+width, y), fill=color, width=5)


def window(a, display):
    lo, hi = np.percentile(display, [1, 99])
    if not hi > lo:
        raise ValueError("missing CT contrast")
    pixels = np.clip((a.astype(float)-lo)/(hi-lo), 0, 1)
    return Image.fromarray(np.rint(pixels*225 + 12).astype("u1")).convert("RGB")


def compact(canvas):
    # Reserve overlay colors explicitly. A CT-dominated adaptive palette can
    # map the smaller colored reference lines to gray.
    swatches = [PAPER, INK, MUTED, TARGET, COMPETITOR, FIT, HIT, "#9db4b6", "#e1e5df", "#c3d2d4"]
    colors = [ImageColor.getrgb(hex_color) for hex_color in swatches]
    colors += [(i, i, i) for i in range(0, 256, 4)] + [(255, 255, 255)]
    for left, right in [(PAPER, INK), (PAPER, MUTED), (INK, TARGET), (INK, COMPETITOR), (INK, FIT)]:
        start, stop = np.array(ImageColor.getrgb(left)), np.array(ImageColor.getrgb(right))
        colors.extend(np.rint(np.linspace(start, stop, 14)[1:-1]).astype(int).tolist())
    palette = Image.new("P", (1, 1))
    palette.putpalette([value for rgb in colors for value in rgb])
    return canvas.quantize(palette=palette, dither=Image.Dither.NONE)


def texture(flat, all_flat, axis, row):
    pic = window(flat, all_flat).resize((WIDTH, WIDTH), Image.Resampling.BILINEAR)
    d = ImageDraw.Draw(pic)
    start = round(24*S)
    # The seed margin is outlined only. No texture-dependent label placement.
    ends = (0, start, WIDTH-1, start) if axis == "z" else (start, 0, start, WIDTH-1)
    d.line(ends, fill=INK, width=3)
    d.line(ends, fill="white", width=1)
    mark = round((row+.5)*S-.5)
    for x in range(0, WIDTH-1, 10):
        d.line((x, mark, x+4, mark), fill=INK, width=4)
        d.line((x, mark, x+4, mark), fill=FIT, width=2)
    return pic


def section(raw, lower, target, other, fitted):
    # Plot centers of the same CT voxels as the full-resolution traces.
    height = round(raw.shape[0]*S)
    pic = window(raw, raw).resize((WIDTH, height), Image.Resampling.BILINEAR)
    scale = 3
    overlay = Image.new("RGBA", (WIDTH*scale, height*scale))
    draw = ImageDraw.Draw(overlay)
    for trace, color, width in [(target, TARGET, 5.5), (other, COMPETITOR, 4), (fitted, FIT, 2.5)]:
        trace = np.where(np.isfinite(trace), trace, np.nan)
        valid = np.isfinite(trace) & (trace >= lower) & (trace < lower + len(raw))
        edge = valid[1:] & valid[:-1]
        # Only the pink trace can switch between different sheets.
        if color == COMPETITOR:
            edge &= np.abs(np.diff(trace)) <= 3
        starts = np.flatnonzero(edge & ~np.r_[False, edge[:-1]])
        stops = np.flatnonzero(edge & ~np.r_[edge[1:], False]) + 1
        for start, stop in zip(starts, stops):
            pts = [(((x+.5)*S-.5)*scale, ((trace[x]-lower+.5)*S-.5)*scale)
                   for x in range(start, stop+1)]
            for ink, size in [(INK, width+1.5), (color, width)]:
                draw.line(pts, fill=ink, width=round(size*scale), joint="curve")
    layer = overlay.resize(pic.size, Image.Resampling.LANCZOS)
    return Image.alpha_composite(pic.convert("RGBA"), layer).convert("RGB")


def read(path):
    with np.load(path, allow_pickle=False) as src:
        return {key: src[key] for key in src.files}


def figure(info, ct_dir, out, gain=None, *, methods=METHODS, labels=None,
           title=None, row=None):
    """Use the same physical and display scales across matched surfaces."""
    cube = str(info["cube"])
    z0, x0 = int(info["z0"]), int(info["x0"])
    axis = str(info["axis"])
    winding = int(info["winding"])
    meta = CUBES[cube]
    if axis not in ("x", "z") or not np.array_equal(info["origin_zyx"], meta["origin_zyx"]):
        raise ValueError("unexpected patch frame")
    ids = [info["modes"].tolist().index(name) for name in methods]
    flat, fits, wrong = [info[name][ids] for name in ("flat", "heights", "wrong")]
    target, competitor = info["target"], info["competitor"]
    ct = load_ct(ct_dir, cube)
    z, x = np.indices((N, N))
    # Check against the source CT before drawing any curves.
    if fits.shape != (3, N, N) or not np.isfinite(fits).all() or fits.min() < 0 or fits.max() > 511:
        raise ValueError("invalid voxel coordinates")
    lo = np.minimum(fits.astype(int), 510)
    frac = fits-lo
    pixels = (1-frac)*ct[z+z0, lo, x+x0] + frac*ct[z+z0, lo+1, x+x0]
    if not np.array_equal(np.rint(pixels).astype("u1"), flat):
        raise ValueError("texture does not match the fitted surface")
    outside = (z if axis == "z" else x) >= 24
    gap = np.abs(competitor-target)
    eligible = outside & (gap >= 10) & (gap <= 36)
    if not np.array_equal(eligible, info["visible"]):
        raise ValueError("assessable sites inconsistent with competing sheets")
    if not np.all(fits[:, ~outside] == target[~outside]):
        raise ValueError("fitted surface does not share the reference seed")
    errors = np.abs(fits-target)
    if row is None:
        row = pick_row(wrong, outside, gain)
    lines = np.vstack((target[row], competitor[row], fits[:, row]))
    present = lines[np.isfinite(lines)]
    depth = max(96, int(np.ceil((present.max()-present.min()+24)/8))*8)
    lower = int(np.clip(round((present.max()+present.min()-depth)/2), 0, ct.shape[1]-depth))
    raw = ct[z0+row, lower:lower+depth, x0:x0+N]
    if raw.shape != (depth, N):
        raise ValueError("invalid section bounds")
    seen = int(info["visible"].sum())
    rates = wrong.sum(axis=(1, 2)) * (100/seen)
    mae = errors[:, outside].mean(axis=1, dtype=float)
    full_z = meta["origin_zyx"][0] + z0 + row
    print(cube, winding, axis, z0, x0, "global Z", full_z, "n", seen, "hit rates", rates, "errors", mae)
    y1, y2 = 177, 177+WIDTH+24
    base = y2+round(depth*S)
    canvas = Image.new("RGB", (1260, base+99), PAPER)
    d = ImageDraw.Draw(canvas)
    if title is None:
        diff = rates[2] - rates[1]
        title = f"Ridge offsets vs initial tangent  /  Competing-sheet hit rate {diff:+.2f} points"
    text(d, (24, 12), title, 28, True)
    text(d, (25, 61), f"Scroll 5   /   w{winding:03d}   /   {N} × {N} voxels   /   Fit toward +{axis.upper()}", 19)
    for left, color, label in [(614, TARGET, "Reference"), (810, COMPETITOR, "Nearest other"), (1045, FIT, "Fitted surface")]:
        stroke(d, left, 74, color, 30)
        text(d, (left+42, 61), label, 18)
    d.line((25, 99, 1232, 99), fill="#c3d2d4", width=2)
    if labels is None:
        labels = ("CT only", "Initial tangent", "Ridge offsets")
    for j, (left, label) in enumerate(zip(COLS, labels, strict=True)):
        text(d, (left, 107), label, 22, True)
        text(d, (left, 141), f"Hits  {rates[j]:.2f}%", 18, True)
        text(d, (left+171, 141), f"Error  {mae[j]:.2f} vx", 18, False, MUTED)
        canvas.paste(texture(flat[j], flat, axis, row), (left, y1))
        canvas.paste(section(raw, lower, target[row], competitor[row], fits[j, row]), (left, y2))
        for k in range(N):
            color = HIT if wrong[j, row, k] else ("#9db4b6" if info["visible"][row, k] else "#e1e5df")
            d.rectangle((left+round(k*S), base+3, left+round((k+1)*S)-1, base+11), fill=color)
    text(d, (24, y1), "Surface CT", 21, True)
    text(d, (24, y1+34), "X right", 17, False, MUTED)
    text(d, (24, y1+59), "Z down", 17, False, MUTED)
    stroke(d, 25, y1+131, "white", 24)
    text(d, (24, y1+150), "Seed edge", 17)
    stroke(d, 25, y1+215, FIT, 24)
    text(d, (24, y1+234), "Slice below", 17)
    text(d, (24, y2), "XY section", 21, True)
    text(d, (24, y2+36), f"Z = {full_z:,}", 17, True)
    text(d, (24, y2+66), "Y down", 17, False, MUTED)
    d.line((25, y2+104, 25+round(50*S), y2+104), fill=INK, width=4)
    text(d, (24, y2+111), "50 voxels", 16)
    text(d, (24, base+21), "Red marks hits on the displayed slice. Rates use all assessable sites. Error is mean absolute Y error outside the seed.", 18)
    text(d, (24, base+54), "Intensities along each fit are shown above the matching XY section. The white line bounds the 24-voxel start.", 18, False, MUTED)
    with out.open("xb") as f:
        compact(canvas).save(f, format="PNG", optimize=True)


def pick_row(wrong, outside, gain):
    """XY section with the largest change in the direction of the selected difference."""
    net = (wrong[1].astype(int) - wrong[2].astype(int)) * outside
    return int(np.argmax((net if gain else -net).sum(axis=1)))


def select(directory):
    """Largest gain and largest loss in hit percentage relative to the straight control."""
    rows = []
    keys = set()
    for path in sorted(directory.glob("s5_*.npz")):
        with np.load(path, allow_pickle=False) as data:
            key = tuple(data[k].item() for k in ("cube", "winding", "z0", "x0", "axis"))
            if key in keys:
                raise ValueError(f"duplicate patch {key}")
            keys.add(key)
            modes = data["modes"].tolist()
            wrong, visible = data["wrong"], data["visible"]
            if np.any(wrong & ~visible):
                raise ValueError("hit outside assessable region")
            change = wrong[modes.index("straight")].sum() - wrong[modes.index("refined")].sum()
            rows.append((Fraction(int(change), int(visible.sum())), key, path))
    if len(rows) != 97:
        raise ValueError("expected the complete 97-trial patch comparison")
    win = min(rows, key=lambda r: (-r[0], r[1]))
    loss = min(rows, key=lambda r: (r[0], r[1]))
    if win[0] <= 0 or loss[0] >= 0:
        raise ValueError("the two expected directions of change are missing")
    return win[2], loss[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("runs", "ct", "out"):
        parser.add_argument("--"+key, required=True, type=Path)
    args = parser.parse_args()
    win, loss = select(args.runs)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, path, gain in (("patch_gain.png", win, True), ("patch_loss.png", loss, False)):
        figure(read(path), args.ct, args.out / name, gain)


if __name__ == "__main__":
    main()
