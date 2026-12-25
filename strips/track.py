"""Free-end local CT strip extension with optional relative fiber displacements.

All geometry uses local ZYX voxel coordinates. Each row is a 9-voxel-wide ruling.
The solver receives the starting position and normal, not later mesh positions.
"""
import numpy as np
from scipy.ndimage import map_coordinates

DEPTH = np.arange(-32, 33)
WIDTH = np.arange(-4, 5)
STEPS = np.arange(49)


def unit(v):
    if not np.isfinite(v).all() or np.linalg.norm(v) < 1e-8:
        raise ValueError("degenerate vector")
    return v / np.linalg.norm(v)


def start_frame(p, normal):
    """Project only the first 12 voxels of the original heading onto the initial plane."""
    s = np.r_[0., np.linalg.norm(np.diff(p, axis=0), axis=1).cumsum()]
    if s[-1] < 12 or (np.diff(s) < 1e-8).any():
        raise ValueError("need a non-degenerate path")
    v = unit(np.array([np.interp(12., s, z) for z in p.T]) - p[0])
    n = unit(normal.astype(float))
    if abs(v @ n) > .65:
        return None
    axis = unit(v - (v @ n)*n)
    return np.array([axis, np.cross(n, axis), n])


def displacements(p, frame):
    c = (p - p[0]) @ frame.T
    x = c[:, 0]
    # Stop on the first reversal, do not extrapolate beyond the path.
    m = np.flatnonzero(np.diff(x) <= 0)
    end = int(m[0])+1 if len(m) else len(x)
    y, z = [np.interp(STEPS, x[:end], w[:end]) for w in c.T[1:]]
    active = (STEPS <= x[end-1]) & (abs(y) <= 6) & (abs(z) <= DEPTH[-1])
    return z, active


def image_cost(ct, start, frame):
    # Each depth hypothesis uses a transverse strip and a central 11-sample
    # intensity profile. Learn the template only at the anchored start.
    full = np.arange(DEPTH[0]-5, DEPTH[-1]+6)
    grid = (start + STEPS[:, None, None, None]*frame[0] + WIDTH[:, None, None]*frame[1] +
            full[:, None]*frame[2])
    intensity = map_coordinates(ct, np.moveaxis(grid, -1, 0), order=1, prefilter=False,
                                output=np.float64, mode="constant", cval=np.nan)
    sections = intensity.mean(axis=1)
    features = np.lib.stride_tricks.sliding_window_view(sections, 11, axis=1)
    good = np.isfinite(features).all(axis=-1)
    if not good[0, len(DEPTH)//2] or not np.all(good.any(axis=1)):
        return None
    z = features - features.mean(axis=2, keepdims=True)
    norm = np.linalg.norm(z, axis=2, keepdims=True)
    z = z / np.maximum(norm, 1e-6)
    template = z[0, len(DEPTH)//2]
    if np.linalg.norm(template) < .9:
        return None
    return np.where(good, 1. - z @ template, np.inf)


def solve(cost, cues):
    """Batch dynamic programming. Entries are (desired height, valid, weight)."""
    values = np.repeat(cost[None], len(cues), axis=0)
    for out, (h, use, weight) in zip(values, cues):
        out += weight * use[:, None] * np.minimum(((DEPTH - h[:, None]) / 6.)**2, 1.)
    delta = np.arange(-2, 3)
    source = np.arange(len(DEPTH))[:, None] + delta
    invalid = (source < 0) | (source >= len(DEPTH))
    move = np.where(invalid, np.inf, .12*abs(delta) + .15*delta**2)
    source = source.clip(0, len(DEPTH)-1)
    score = np.full((len(cues), len(DEPTH)), np.inf)
    score[:, len(DEPTH)//2] = 0.
    parent = []
    for j in STEPS[1:]:
        options = score[:, source] + move
        idx = np.argmin(options, axis=-1)
        parent.append(source[np.arange(len(DEPTH)), idx])
        score = options.min(axis=-1) + values[:, j]
    if not np.all(np.isfinite(score).any(axis=1)):
        return None
    rev = [np.argmin(score, axis=1)]
    for link in reversed(parent):
        rev.append(link[np.arange(len(cues)), rev[-1]])
    return DEPTH[np.stack(rev[::-1], axis=1)]


def unwrap(ct, start, frame, heights):
    """Return a ruled coordinate field [along, across, ZYX] and flattened CT strip."""
    coords = (start + STEPS[:, None, None]*frame[0] + WIDTH[:, None]*frame[1] +
              heights[:, None, None]*frame[2])
    pixels = map_coordinates(ct, np.moveaxis(coords, -1, 0), order=1, prefilter=False,
                             output=np.float64, mode="constant", cval=np.nan)
    if not np.isfinite(pixels).all():
        raise ValueError("outside volume")
    return coords, pixels
