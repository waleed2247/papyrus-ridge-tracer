"""Exploratory subvoxel profiles for UNREVIEWED Ridge seeds. Never edits an NML or a label."""
import numpy as np
from scipy.ndimage import map_coordinates


def _unit(x):
    norm = np.linalg.norm(x, axis=-1, keepdims=True)
    if np.any(norm < 1e-8):
        raise ValueError("undefined tangent")
    return x / norm


def _local_line(s):
    # Predict each point by local linear regression on arclength.
    ds = s[None, :] - s[:, None]
    w = np.exp(-.5 * (ds / 6.) ** 2)
    a, b, c = [(w * ds**j).sum(1)[:, None] for j in range(3)]
    return w * (c - b * ds) / (a*c - b*b)


def candidates(path, mask, ct):
    """Propose positions in ZYX without dropping, trimming or joining any path."""
    p = np.asarray(path, dtype=float)
    if mask.shape != ct.shape or len(p) < 3 or (p < 0).any() or (p > np.asarray(ct.shape)-1).any():
        raise ValueError("bad frame or path")
    s = np.r_[0., np.linalg.norm(np.diff(p, axis=0), axis=1).cumsum()]
    if (np.diff(s) <= 0).any():
        raise ValueError("repeated node")
    axis = _unit(np.array([np.interp(s+7, s, v) - np.interp(s-7, s, v) for v in p.T]).T)
    u = _unit(np.cross(axis, np.eye(3)[np.argmin(abs(axis), axis=1)]))
    v = np.cross(axis, u)
    theta = np.arange(16)[:, None] * (np.pi / 8)
    rays = u[:, None] * np.cos(theta) + v[:, None] * np.sin(theta)
    radii = np.array([1, 2, 3, 4, 6])[:, None, None]
    offset = rays[:, None] * radii
    grid = np.moveaxis(p[:, None, None] + offset, -1, 0)

    def centroid(values):
        weights = values[:, :-1, :, None] * radii[:-1]
        return (offset[:, :-1] * weights).sum((1, 2)) / np.maximum(1., weights.sum((1, 2)))

    def read(volume):
        return map_coordinates(volume, grid, output=np.float64, order=1, mode="nearest",
                               prefilter=False)

    m = centroid(read(mask))
    raw = read(ct)
    c = centroid(np.maximum(0, raw - np.median(raw[:, -1], axis=1)[:, None, None]))
    smoother = _local_line(s)

    def adjust(delta):
        shift = smoother @ (p + delta) - p
        shift -= axis * (axis * shift).sum(1)[:, None]
        shift /= np.maximum(1., np.linalg.norm(shift, axis=1, keepdims=True)/2.)
        # Keep every original integer cell and therefore the original edge boxes.
        return np.clip(p + np.clip(shift, -.49, .49), 0, np.array(ct.shape)-1)

    return {"original": p, "smooth": adjust(0.), "mask": adjust(.75*m),
            "ct": adjust(.15*c), "combined": adjust(.75*m + .15*c)}


def proposals(skeleton, mask, ct, cube):
    """Return proposals keyed by original seed ID for a complete verified NML."""
    import re

    if ct.ndim != 3 or ct.dtype != np.uint8 or mask.shape != ct.shape:
        raise ValueError("expected aligned mask and uint8 CT")
    result = {}
    for i, seed in enumerate(skeleton.fibers, 1):
        p = seed.coords
        if (seed.id != i or not re.fullmatch(rf"UNREVIEWED {re.escape(cube)} id=[1-9]\d* seed={i}",
                                             seed.name)
                or not np.array_equal(p, np.rint(p))
                or not seed.in_bounds_mask(ct.shape).all()
                or not mask[tuple(p.astype(int).T)].all()
                or not np.array_equal(seed.edges, np.column_stack((np.arange(len(p)-1),
                                                                   np.arange(1, len(p)))))):
            raise ValueError("expected unedited UNREVIEWED Ridge path")
        if np.linalg.norm(p[-1] - p[0]) < 50:
            continue
        options = candidates(p, mask, ct)
        if any(not np.array_equal(p, np.rint(q)) for q in options.values()):
            raise ValueError("subvoxel adjustment left a source voxel")
        result[i] = options
    if not result:
        raise ValueError("no eligible seeds")
    return result
