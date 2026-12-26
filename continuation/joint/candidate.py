"""CT-only growth from an approved edge on PHerc. 332.

Use the same CT crop, level and tangent frame as the original pilot.
No reference, tracks, fibres, or competing predictions enter this function.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.linalg import solve_banded

from edge_grid import frame


def _tensors(ct, basis):
    """Six unique entries in the forward, row and normal frame."""
    gradients = [ndi.gaussian_filter(ct, .8, order=axis, output=np.float32)
                 for axis in np.eye(3, dtype=int)]

    def project(d):
        return (gradients[0] * np.float32(d[2]) + gradients[1] * np.float32(d[1])
                + gradients[2] * np.float32(d[0]))

    f, r, n = map(project, basis)
    del gradients

    def pool(a):
        ndi.gaussian_filter(a, 1., output=a)
        return ndi.gaussian_filter(a[::2, ::2, ::2].copy(), 3.5)

    return [pool(a*b) for a, b in [(f, f), (f, n), (n, n), (r, n), (r, r), (r, f)]]


def _normal(fields, p, floor, factor):
    # L2 XYZ to local L3 ZYX, followed by half-rate tensor coordinates.
    loc = ((p[:, ::-1] - (factor-1)/2)/factor - floor)/2
    if not ((loc >= .5) & (loc < np.asarray(fields[0].shape) - 1.5)).all():
        raise ValueError("growth outside CT tensor crop")
    ff, fn, nn, rn, rr, rf = [ndi.map_coordinates(m, loc.T, order=1, mode="nearest")
                              for m in fields]
    mat = np.stack([ff, rf, fn, rf, rr, rn, fn, rn, nn], axis=1).reshape(-1, 3, 3)
    values, vectors = np.linalg.eigh(mat)
    if not (values[:, -1] > 0).all():
        raise ValueError("no CT gradient support")
    return vectors[:, :, -1]


def _offsets(trial, direction, slope, dy):
    # Minimize ||h||² + w ||Dh - residual||², D the forward row difference.
    # The residual uses the average direction of each pair, a local linearization.
    axis = direction[:-1] + direction[1:]
    axis = axis / np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-8)
    gap = (np.diff(trial, axis=0) * axis).sum(1)
    residual = np.clip(dy * ((slope[1:] + slope[:-1]) * .5) - gap, -2., 2.)
    w = 1.2
    a = np.zeros((3, len(trial)))
    a[0, 1:] = a[2, :-1] = -w
    a[1] = 1 + 2*w
    a[1, [0, -1]] -= w
    rhs = (np.r_[0, residual] - np.r_[residual, 0])*w
    return solve_banded((1, 1), a, rhs)


def solve(band, ct, floor, factor, cell=47.46/9.596, *, couple=True):
    """Return the 40×40 float32 XYZ extension, with all rows updated jointly.

    band contains only the known 40×40 XYZ strip at L2. ct is a uint8 L3
    volume in ZYX order. floor is its global L3 origin, also in ZYX.
    Set couple=False to remove only the row-offset correction.
    """
    band = np.asarray(band, dtype=np.float64)
    floor = np.asarray(floor, dtype=np.float64)
    if band.shape != (40, 40, 3) or not np.isfinite(band).all() or (band < 0).any():
        raise ValueError("expected approved 40 by 40 XYZ strip")
    if ct.ndim != 3 or ct.dtype != np.uint8 or factor != 2:
        raise ValueError("expected level-3 uint8 CT, factor two")
    if floor.shape != (3,) or not np.isfinite(floor).all() or not np.isfinite(cell) or cell <= 0:
        raise ValueError("invalid CT origin or step")
    basis = frame(band)
    if not np.allclose(np.asarray(basis) @ np.asarray(basis).T, np.eye(3), atol=1e-6):
        raise ValueError("degenerate edge frame")
    f, r, n = basis
    fields = _tensors(ct, basis)
    p = band[:, -1].copy()
    dy = np.diff(p @ r)
    init = ndi.gaussian_filter1d(p - band[:, -8], 1.5, axis=0)
    angle = np.arctan2(init @ n, init @ f)
    out = np.empty((40, 40, 3), dtype="<f4")
    for j in range(40):
        for _ in range(3):
            v = _normal(fields, p, floor, factor)
            # v and -v describe the same local plane.
            target = np.arctan2(-v[:, 0], v[:, 2])
            change = (target - angle + np.pi/2) % np.pi - np.pi/2
            angle += .65*np.clip(change, -.35, .35)
            angle = ndi.gaussian_filter1d(angle, .6, mode="nearest")
            s, c = np.sin(angle), np.cos(angle)
            trial = p + (cell/3)*(c[:, None]*f + s[:, None]*n)
            if couple:
                direction = -s[:, None]*f + c[:, None]*n
                u = -v[:, 0]*s + v[:, 2]*c
                slope = -u*v[:, 1]/(u*u + .001)
                shift = _offsets(trial, direction, slope, dy)
                p = trial + direction*shift[:, None]
            else:
                p = trial
        out[:, j] = p
    _normal(fields, p, floor, factor)
    return out
