"""In-memory comparison layer for a v1.3 host. No file writes or mesh operations."""
from dataclasses import dataclass
import numpy as np

from .core import Grid, MAP, Review, digest, native_window, _rim
from .loader import MANIFEST


@dataclass(frozen=True)
class Overlay:
    """Absolute host grid indices and detached XYZ copies, always display-only."""
    rc: np.ndarray
    before: np.ndarray
    preview: np.ndarray
    decision: str
    method: str
    window_sha256: str


def overlay(target: Grid, view: Review, method: str, *, diagnostic=False):
    """Match a live PHerc. 139 start-pack target to one preview before drawing.

    A HOLD/KEEP or unselected proposal requires diagnostic=True. This explicit
    opt-in allows historic comparisons, never write-back. Supply a fresh target
    from load_grid for the current display. Do not load coordinates from HTML.
    """
    r = view.report
    if (target.scan != '20260102150214' or r.get('scan') != target.scan
            or target.turn != r.get('turn') or r.get('stride') != 3
            or r.get('mode') != 'review_only' or r.get('automatic_write') is not False
            or r.get('map_sha256') != MAP or type(diagnostic) is not bool):
        raise ValueError('Expected the native v1.3 review and a boolean diagnostic flag')
    expected = MANIFEST['files'].get(f'w{target.turn:03}')
    if not expected or target.hashes != expected or r['input_files'][1] != expected:
        raise ValueError('Host target differs from the archived winding')
    if method not in view.previews:
        raise ValueError('No such preview')
    if not diagnostic and (r.get('decision') != 'REDRAW' or r.get('selection') != method):
        raise ValueError('Only a selected redraw can be shown without diagnostic mode')
    sl = native_window(target, r['center_rc'])
    a, b = target.xyz[sl], view.previews[method]
    if (r['origin_rc'] != [s.start for s in sl] or digest(a) != r['window_sha256']
            or not np.array_equal(a, view.original)
            or b.shape != a.shape or b.dtype != a.dtype
            or not np.isfinite(b).all() or (b < 0).any()
            or digest(b) != r['metrics'][method]['native_sha256']):
        raise ValueError('Host window or preview has changed')
    i,j = np.nonzero((a != b).any(axis=-1))
    fixed = _rim(len(a), 3)
    if np.any(target.protected[sl] & ~fixed) or np.any(fixed[i,j]):
        raise ValueError('Protected or fixed points in review')
    points = np.column_stack((i + sl[0].start, j + sl[1].start))
    old, new = a[i,j].copy(), b[i,j].copy()
    for data in (points, old, new):
        data.setflags(write=False)
    return Overlay(points, old, new, r['decision'], method, r['window_sha256'])
