"""Geometry for evaluation. Reference surfaces are proxies for local sheet identity."""
import numpy as np
from scipy.spatial import cKDTree

from track import STEPS


class Surface:
    def __init__(self, triangles, ids):
        self.t = np.asarray(triangles, float)
        self.ids = np.asarray(ids)
        if self.t.shape != (len(ids), 3, 3) or not np.isfinite(self.t).all():
            raise ValueError("invalid reference mesh")
        self.centers = self.t.mean(1)
        self.tree = cKDTree(self.centers)
        self.radius = np.max(np.linalg.norm(self.t-self.centers[:, None], axis=2), initial=0.)

    def anchor(self, p):
        # Orthogonal projection must be interior to a triangle, within six voxels.
        ix = np.array(sorted(self.tree.query_ball_point(p, self.radius+6)), int)
        a, b, c = self.t[ix].transpose(1, 0, 2)
        u, v = b-a, c-a
        n = np.cross(u, v)
        size = np.linalg.norm(n, axis=1)
        n /= np.maximum(size[:, None], 1e-10)
        d = np.sum(n * (p-a), axis=1)
        r = p - a - d[:, None] * n
        s = np.sum(n * np.cross(r, v), axis=1) / np.maximum(size, 1e-10)
        t = np.sum(n * np.cross(u, r), axis=1) / np.maximum(size, 1e-10)
        ok = (size > 1e-6) & (s >= 0) & (t >= 0) & (s+t <= 1) & (abs(d) <= 6)
        if not ok.any():
            return None
        i = np.argmin(np.where(ok, abs(d), np.inf))
        if np.any(ok & (self.ids[ix] != self.ids[ix[i]]) & (abs(d) < abs(d[i])+2)):
            return None
        return p-d[i]*n[i], n[i], self.ids[ix[i]]

    def scan(self, start, frame, ident, initial_limit=.05):
        # Intersect every center ray with all reference triangles up to 42 vx
        # from the starting plane. Reject a folded or missing target.
        ix = np.asarray(self.tree.query_ball_point(start + 24*frame[0], self.radius+50), int)
        tri = (self.t[ix]-start) @ frame.T
        z = (np.min(tri[:, :, 1], axis=1) <= 1e-7) & (np.max(tri[:, :, 1], axis=1) >= -1e-7)
        a, b, c = tri[z].transpose(1, 0, 2)
        u, v = b-a, c-a
        det = u[:, 0]*v[:, 1] - v[:, 0]*u[:, 1]
        x = STEPS - a[:, 0:1]
        y = -a[:, 1:2]
        with np.errstate(divide="ignore", invalid="ignore"):
            s = (x*v[:, 1:2]-y*v[:, 0:1])/det[:, None]
            t = (y*u[:, 0:1]-x*u[:, 1:2])/det[:, None]
            height = a[:, 2:3]+s*u[:, 2:3]+t*v[:, 2:3]
        valid = ((abs(det[:, None]) > 1e-7) & (s >= -1e-7) & (t >= -1e-7) &
                 (s+t <= 1+1e-7) & (abs(height) <= 42))
        same = self.ids[ix][z] == ident
        near = np.where(valid & same[:, None], height, np.inf).min(axis=0, initial=np.inf)
        far = np.where(valid & same[:, None], height, -np.inf).max(axis=0, initial=-np.inf)
        if (not np.isfinite(near).all() or np.any(far-near > .05) or abs(near[0]) > initial_limit
                or np.any(np.abs(near) > 32) or np.max(abs(np.diff(near))) > 2):
            return None
        other = np.where(valid[~same], height[~same], np.inf)
        gap = np.min(abs(other - near), axis=0, initial=np.inf)
        # Count evidence only at separable crossings, independent of predictions.
        assessable = (gap >= 10.) & (gap <= 36.)
        if not assessable[0] or assessable.sum() < 40:
            return None
        return near, other, assessable


def measure(prediction, target, others, visible):
    error = abs(prediction-target)
    wrong = np.min(abs(others-prediction), axis=0, initial=np.inf)
    switched = visible & (wrong + 2 <= error) & (wrong <= 7)
    longest = max((len(run) for run in ''.join(switched.astype(int).astype(str)).split('0')), default=0)
    return dict(jump=int(longest >= 8), run=longest, wrong=int(switched.sum()),
                mae=round(float(error.mean()), 5), end=round(float(error[-1]), 5))
