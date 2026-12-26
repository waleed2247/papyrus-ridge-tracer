"""Paired PHerc. 332 CT views. No scores, fitting or network access."""
import base64
from hashlib import sha256
from io import BytesIO
from itertools import product
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates


def _read(cache, lo, hi, pins):
    """Read the requested XYZ box, inclusive. Unavailable CT stays masked."""
    data = np.full(tuple((hi - lo + 1)[::-1]), np.nan, dtype=np.float32)
    for ijk in product(*(range(a // 128, b // 128 + 1) for a, b in zip(lo, hi))):
        key = '1_' + '_'.join(map(str, ijk[::-1]))  # level relative to L2
        if pins is not None and key not in pins:
            continue
        if not (cache / key).is_file():
            if pins is None:
                continue
            raise ValueError(f'Missing CT chunk {key}')
        raw = (cache / key).read_bytes()
        if pins is not None and sha256(raw).hexdigest() != pins[key]:
            raise ValueError(f'Changed CT chunk {key}')
        chunk = np.frombuffer(raw, 'u1').reshape(128, 128, 128)
        origin = np.array(ijk) * 128
        a, b = np.maximum(lo, origin), np.minimum(hi + 1, origin + 128)
        data[tuple(map(slice, a - lo, b - lo))[::-1]] = chunk[
            tuple(map(slice, a - origin, b - origin))[::-1]]
    return data


def _section(grid, z):
    """Intersect triangles with an XY plane in L3 coordinates, splitting on AC."""
    a, b, c, d = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
    triangles = np.stack([a, b, c, a, c, d], 2).reshape(-1, 3, 3)
    below = triangles[..., 2] < z
    ii, jj = np.nonzero(below != np.roll(below, -1, axis=1))
    start, end = triangles[ii, jj], triangles[ii, (jj + 1) % 3]
    t = (z - start[:, 2]) / (end[:, 2] - start[:, 2])
    xy = start[:, :2] + t[:, None] * (end - start)[:, :2]
    return xy.reshape(-1, 2, 2)


def _uri(array, low, high):
    # 64 gray levels after windowing. The extra palette entry marks missing CT.
    valid = np.isfinite(array)
    value = np.where(valid, array, low)
    gray = np.rint(63 * np.clip((value - low) / (high - low), 0, 1)).astype('u1')
    gray[~valid] = 64
    img = Image.fromarray(gray)
    img.putpalette([round(v * 255 / 63) for v in range(64) for _ in range(3)] + [59, 78, 111])
    buffer = BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode()


def plate(case, P, old, new, cache, target, pins=None):
    """Write an SVG comparing two complete L2 fits against the reference.

    Pass pins from the associated ct*.json to restrict and verify the source.
    All views have the same intensity window and XY field of view. The Z plane
    is the nearest L3 slice to the median Z of the last supplied seed column.
    """
    meshes = [np.asarray(g, float) for g in (old, new, P)]
    for g in meshes:
        if (g.shape != (40, 80, 3) or not np.isfinite(g).all() or (g < 0).any()
                or not np.array_equal(g[:, :40], meshes[-1][:, :40])):
            raise ValueError('Need complete 40 by 80 grids with identical seeds')
    grids = [(g[:, 32:] - 0.5) / 2 for g in meshes]
    z = int(np.rint(np.median(grids[-1][:, 7, 2])))
    seed = _section(grids[-1][:, :8], z)
    growth = [_section(g[:, 7:], z) for g in grids]
    pts = np.concatenate([seed] + growth).reshape(-1, 2)
    if not len(pts):
        raise ValueError('Selected XY plane misses all surfaces')
    # Frame all three intersections at native aspect with a shared margin.
    w, h = 376, 312
    unit = np.ceil(max(128 / w, *((np.ptp(pts, axis=0) + 26) / [w, h])) * 8) / 8
    span = np.array([w, h]) * unit
    xy0 = np.floor((pts.min(0) + pts.max(0) - span) / 2).astype(int)
    xy1 = xy0 + span.astype(int)
    lo = np.floor(np.min(grids, axis=(0, 1, 2))).astype(int) - 1
    hi = np.ceil(np.max(grids, axis=(0, 1, 2))).astype(int) + 1
    lo[:2] = np.minimum(lo[:2], xy0)
    hi[:2] = np.maximum(hi[:2], xy1 - 1)
    if np.prod(hi - lo + 1, dtype=float) > 32e6:
        raise ValueError('Unexpected CT extent')
    ct = _read(Path(cache), lo, hi, pins)
    x, y = xy0 - lo[:2]
    section = ct[z - lo[2], y:y+int(span[1]), x:x+int(span[0])]
    # Bilinear interpolation of XYZ, followed by trilinear CT sampling.
    uv = np.mgrid[0:39:98j, 0:47:118j]
    samples = []
    for g in grids:
        xyz = np.array([map_coordinates(plane, uv, order=1)
                        for plane in np.moveaxis(g - lo, -1, 0)])
        samples.append(map_coordinates(ct, xyz[::-1], order=1))
    views = [section] + samples
    if any(not np.isfinite(a).any() for a in views):
        raise ValueError('CT missing for an entire panel')
    low, high = np.nanpercentile(section, [1, 99])
    if high <= low:
        raise ValueError('No CT contrast')
    missing = any(np.isnan(a).any() for a in views)
    gray, dark, cyan, orange = '#425569', '#132638', '#39f5fc', '#ffb048'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           'width="1224" height="942" viewBox="0 0 1224 942">',
           f'<title>PHerc. 332 · {escape(str(case))} · paired CT views</title>',
           '<rect width="100%" height="100%" fill="#f5f7f9"/>',
           f'<defs><image id="xy" width="{w}" height="{h}" xlink:href="{_uri(section, low, high)}"/></defs>',
           '<g font-family="DejaVu Sans, sans-serif">']
    add = svg.append

    def label(x, y, content, size=16, color=gray, weight=400):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}">{escape(str(content))}</text>')

    def trace(lines, color):
        if not len(lines):
            return
        p = (lines - xy0 + .5) / unit
        path = ''.join(f'M{a:.1f} {b:.1f}L{c:.1f} {d:.1f}' for a,b,c,d in p.reshape(-1,4))
        # Draw a casing beneath overlays for contrast on light and dark sheets.
        for width, ink in [(4, '#132638'), (2.4, color)]:
            add(f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="{width}" '
                'stroke-linecap="round"/>')

    label(32, 42, f'PHerc. 332   /   {case}', 25, dark, 700)
    label(32, 78, f'XY section   ·   L3 z = {z}   ·   19.192 µm per voxel', 17)
    for i, (word, ink) in enumerate([('Seed', 'white'), ('Growth', cyan), ('Reference', orange)]):
        x = 714 + i * 152
        add(f'<rect x="{x}" y="60" width="38" height="22" rx="4" fill="{dark}"/>')
        add(f'<path d="M{x+6} 71h26" stroke="{ink}" stroke-width="3"/>')
        label(x + 46, 77, word, 15)
    label(32, 529, 'CT sampled on each surface', 20, dark, 700)
    label(375, 529, 'Last 8 seed columns at left   /   40 predicted or reference columns at right', 16)
    add('<defs><g id="common">')
    trace(seed, 'white')
    trace(growth[2], orange)
    add('</g></defs>')
    for i, name in enumerate(('Prior CT', 'Joint CT', 'Reference')):
        x = 32 + 392 * i
        label(x, 122, name, 20, dark, 700)
        add(f'<g transform="translate({x} 137)"><use xlink:href="#xy"/>')
        if i < 2:
            trace(growth[i], cyan)
        add('<use xlink:href="#common"/></g>')
        length = .5 / (.019192 * unit)
        add(f'<path d="M{x} 471h{length:.2f}" stroke="{dark}" stroke-width="4"/>')
        label(x + length + 11, 476, '0.5 mm', 14)
        add(f'<image x="{x}" y="547" width="{w}" height="{h}" preserveAspectRatio="none" '
            f'xlink:href="{_uri(samples[i], low, high)}"/>')
        edge = x + w * (.5 + 7 * 117 / 47) / 118
        add(f'<path d="M{edge:.2f} 547v{h}" stroke="white" stroke-width="2" stroke-dasharray="6 5"/>')
    note = '   ·   Blue = uncached CT' if missing else ''
    label(32, 892, f'All panels share the XY contrast window ({low:.1f}–{high:.1f}). '
          f'Orange covers cyan where curves coincide.{note}', 15)
    label(32, 919, 'Lower panels use mesh coordinates. The dashed line is the seed edge. '
          'A single section cannot verify sheet identity.', 15)
    add('</g></svg>')
    Path(target).write_text('\n'.join(svg) + '\n', encoding='utf-8')
