"""Local CT starting plane and additional controls. No mesh or labels."""
import numpy as np
from scipy.ndimage import gaussian_filter

from track import start_frame, displacements, image_cost, solve

MODES = ("ct_only", "straight", "reflected", "integer", "refined", "weak", "strong")
AUTO_MODES = MODES + ("flat", "blend")


def orientation(ct, path):
    """Normal from the dominant local 3-D gradient direction at the first point."""
    c = np.rint(path[0]).astype(int)
    if (c < 12).any() or (c+12 >= ct.shape).any():
        return None
    block = ct[tuple(slice(i-12, i+13) for i in c)].astype(float)
    g = np.stack([gaussian_filter(block, 1.5, order=k) for k in np.eye(3, dtype=int)])
    weights = np.exp(-((np.indices(block.shape)-12)**2).sum(axis=0) / 50.)
    tensor = (g * weights).reshape(3, -1) @ g.reshape(3, -1).T
    values, vectors = np.linalg.eigh(tensor)
    if values[-1] <= 1e-7 or values[-1] - values[-2] <= 1e-9:
        return None
    n = vectors[:, -1]
    return start_frame(path, n * np.sign(n[np.argmax(abs(n))]))


def fit(ct, start, frame, path, adjusted, extra=False):
    """The fit sees the starting frame, local scan and selected path only."""
    cost = image_cost(ct, start, frame)
    if cost is None:
        return None
    h, ok = displacements(path, frame)
    r, valid = displacements(adjusted, frame)
    conditions = [(h, ok, 0.), (0*h, ok, .6), (-h, ok, .6), (h, ok, .6),
                  (r, valid, .6), (r, valid, .3), (r, valid, 1.2)]
    if extra:
        full = np.ones_like(ok)
        conditions += [(0*h, full, .6), (.5*r*valid, full, .6)]
    results = solve(cost, conditions)
    if results is None:
        return None
    return results, int(ok[1:].sum()), int(valid[1:].sum())


def automatic(ct, path, adjusted):
    frame = orientation(ct, path)
    if frame is None:
        return None, None
    return frame, fit(ct, path[0], frame, path, adjusted, extra=True)
