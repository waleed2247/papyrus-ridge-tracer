"""Read-only point to triangulated grid queries, in the caller's XYZ units."""

import numpy as np


def _dot(a, b):
    return np.einsum("ij,ij->i", a, b)


def _project(p, tri):
    """Closest points for corresponding rows of finite, nondegenerate triangles."""
    a, b, c = tri.transpose(1, 0, 2)
    ab, ac, ap = b - a, c - a, p - a
    n = np.cross(ab, ac)
    n2 = _dot(n, n)
    # Barycentric coordinates of the perpendicular projection, scaled by |n|².
    u = _dot(ap, np.cross(ac, n))
    v = _dot(ap, np.cross(n, ab))
    inside = (u >= 0) & (v >= 0) & (u + v <= n2)
    q = p - n * (_dot(ap, n) / n2)[:, None]
    if inside.all():
        return q
    # Outside the face the minimum lies on one of its three closed edges.
    outside = ~inside
    target = p[outside]
    best = np.full(len(target), np.inf)
    foot = np.empty_like(target)
    for start, end in ((a, b), (b, c), (c, a)):
        x = start[outside]
        edge = end[outside] - x
        t = np.clip(_dot(target - x, edge) / _dot(edge, edge), 0.0, 1.0)
        closest = x + t[:, None] * edge
        d = target - closest
        d2 = _dot(d, d)
        use = d2 < best
        foot[use] = closest[use]
        best[use] = d2[use]
    q[outside] = foot
    return q


def _faces(xyz, valid, trusted, low, high):
    """Stream cells overlapping the whole query box, including long triangles."""
    step = max(1, 131072 // xyz.shape[1])
    for row in range(0, xyz.shape[0] - 1, step):
        strip = xyz[row:row + step + 1]
        mask = valid[row:row + step + 1] & np.isfinite(strip).all(axis=2)
        keep = mask[:-1, :-1] & mask[1:, 1:] & (mask[1:, :-1] | mask[:-1, 1:])
        for k in range(3):
            if not keep.any():
                break
            for side in (strip[:, :, k] >= low[k], strip[:, :, k] <= high[k]):
                keep &= side[:-1, :-1] | side[1:, 1:] | side[:-1, 1:] | side[1:, :-1]
        ii, jj = np.nonzero(keep)
        for start in range(0, len(ii), 2048):
            i = ii[start:start + 2048]
            j = jj[start:start + 2048]
            for dr, dc in ((0, 1), (1, 0)):
                use = mask[i + dr, j + dc]
                if not use.any():
                    continue
                r = i[use, None] + [0, dr, 1] + row
                c = j[use, None] + [0, dc, 1]
                tri = xyz[r, c].astype(np.float64, copy=False)
                normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                good = _dot(normal, normal) > 0
                if good.any():
                    yield tri[good], trusted[r, c].all(axis=1)[good]


def _pairs(p, tri, limit2):
    """Cull by triangle boxes. A first vertex provides a safe upper bound."""
    lower = tri.min(axis=1)
    upper = tri.max(axis=1)
    for start in range(0, len(p), 128):
        query = p[start:start + 128]
        seed = np.zeros((len(query), len(tri)))
        bound = np.zeros_like(seed)
        for k in range(3):
            x = query[:, k, None]
            seed += (x - tri[:, 0, k]) ** 2
            bound += np.maximum(0.0, np.maximum(lower[:, k] - x, x - upper[:, k])) ** 2
        cap = np.minimum(limit2[start:start + len(query)], seed.min(axis=1))
        # Leave room for rounding at a shared edge or a tied nearest face.
        i, j = np.nonzero(bound <= (cap * (1 + 1e-12) + 1e-20)[:, None])
        for first in range(0, len(i), 32768):
            yield start + i[first:first + 32768], j[first:first + 32768]


def distances(points, xyz, valid, trusted, *, radius):
    """Return (distance, projection, ok) for each point in (..., 3).

    Grid coordinates are (rows, columns, 3). Both masks must be boolean.
    Faces use the top-left to bottom-right diagonal. Drop a face if any of its
    three vertices is invalid or nonfinite, or its area is zero. Mark holes and
    sentinel values invalid explicitly. A valid but untrusted face still counts
    geometrically and makes ok false when nearest, including numerical ties.

    The radius is inclusive. Missing support returns inf, NaN coordinates and
    False. The projection on tied faces is one minimiser. No extrapolation.
    """
    points, xyz, valid, trusted, radius = map(np.asarray, (points, xyz, valid, trusted, radius))
    if (points.shape[-1:] != (3,) or points.dtype.kind not in "iuf"
            or not np.isfinite(points).all()):
        raise ValueError("Expected finite real XYZ queries with shape (..., 3)")
    if xyz.ndim != 3 or xyz.shape[2] != 3 or xyz.dtype.kind not in "iuf":
        raise ValueError("Expected real XYZ grid with shape (rows, columns, 3)")
    if any(m.shape != xyz.shape[:2] or m.dtype.kind != "b" for m in (valid, trusted)):
        raise ValueError("Expected boolean masks matching the grid")
    if radius.ndim or radius.dtype.kind not in "iuf" or not np.isfinite(radius) or radius < 0:
        raise ValueError("Expected finite nonnegative scalar radius")
    radius = float(radius)
    p = points.astype(np.float64, copy=False).reshape(-1, 3)
    best = np.full(len(p), np.inf)
    unsafe = np.full(len(p), np.inf)
    projected = np.full_like(p, np.nan)
    if len(p) and min(xyz.shape[:2]) >= 2:
        low = np.nextafter(p.min(axis=0) - radius, -np.inf)
        high = np.nextafter(p.max(axis=0) + radius, np.inf)
        for tri, safe in _faces(xyz, valid, trusted, low, high):
            for i, j in _pairs(p, tri, np.minimum(best, radius * radius)):
                foot = _project(p[i], tri[j])
                delta = foot - p[i]
                d2 = _dot(delta, delta)
                np.minimum.at(best, i, d2)
                bad = ~safe[j]
                np.minimum.at(unsafe, i[bad], d2[bad])
                # Pick one minimiser deterministically even for repeated rows.
                wins = (d2 == best[i]) & (d2 <= radius * radius)
                which = np.flatnonzero(wins)
                if which.size:
                    ids, first = np.unique(i[which], return_index=True)
                    projected[ids] = foot[which[first]]
    best[best > radius * radius] = np.inf
    ok = np.isfinite(best) & ~np.isclose(unsafe, best, rtol=1e-12, atol=1e-20)
    shape = points.shape[:-1]
    return np.sqrt(best).reshape(shape), projected.reshape(points.shape), ok.reshape(shape)
