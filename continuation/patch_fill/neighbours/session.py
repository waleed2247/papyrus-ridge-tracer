"""Reusable, read-only host session for PHerc. 139 start pack v1.3.

One session per host worker. Keep source files unchanged, discard the session
after any input change and close it when the display no longer needs it.
"""
from collections import OrderedDict
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from .core import PROFILES, Review, _weights, native_window, review
from .loader import MANIFEST, _hashes, verified
from .overlay import overlay as _overlay


class _RowIndex:
    """Conservative scanner-Z bounds for each whole row of cells."""
    def __init__(self, grid):
        self.grid = grid
        z = grid.xyz[..., 2]
        lo = np.min(z, axis=1, where=grid.valid, initial=np.inf)
        hi = np.max(z, axis=1, where=grid.valid, initial=-np.inf)
        # The Z range of any triangle is bounded by its vertices. Include
        # both rows of every cell, even if neither row lies in the search slab.
        self.low = np.minimum(lo[:-1], lo[1:]).astype(float)
        self.high = np.maximum(hi[:-1], hi[1:]).astype(float)

    def crop(self, lo, hi):
        grid = self.grid
        # Match distance._faces strip boundaries and full width. This keeps
        # traversal order and projection choice on tied nearest triangles.
        step = max(1, 131072 // grid.xyz.shape[1])
        cells = np.flatnonzero((self.low <= hi) & (self.high >= lo))
        if not cells.size:
            return grid  # no invented support in empty regions
        first = (int(cells[0]) // step) * step
        stop = min(len(grid.xyz), (int(cells[-1]) // step + 1) * step + 1)
        if first == 0 and stop == len(grid.xyz):
            return grid
        sl = slice(first, stop)
        return replace(grid, xyz=grid.xyz[sl], valid=grid.valid[sl],
                       trusted=grid.trusted[sl], protected=grid.protected[sl])


def _inspect(target, previous, following, center, tear, host_diagonal):
    """Use exactly the full-window policy. The slab is a speed hint only."""
    kwargs = {"host_diagonal": host_diagonal}
    sl = native_window(target, center)
    full = (previous.grid, following.grid)
    if tear or not target.valid[sl].all():
        return review(target, *full, center, tear=tear, **kwargs)
    z = target.xyz[sl][..., 2]
    pitch = PROFILES[target.scan][0]
    # The first margin is speculative. Check every actual preview below.
    # The second covers the inclusive 500 µm search of distance.distances.
    lo, hi = float(z.min()) - 500/pitch, float(z.max()) + 500/pitch
    slab = np.nextafter(lo-500/pitch, -np.inf), np.nextafter(hi+500/pitch, np.inf)
    view = review(target, previous.crop(*slab), following.crop(*slab), center, **kwargs)
    # The proposals use only the target. Test all of them, even on a HOLD.
    # Any outlier forces an uncropped replay before the caller sees a result.
    for q in view.previews.values():
        if float(q[..., 2].min()) < lo or float(q[..., 2].max()) > hi:
            return review(target, *full, center, **kwargs)
    return view


def _key(turn, row, column):
    if (type(turn) is not int or not 69 <= turn <= 71 or type(row) is not int
            or type(column) is not int or min(row, column) < 15):
        raise ValueError('Use winding 69–71 and zero-based native row and column with a full rim')
    return turn, row, column


class SiteSession:
    """Review multiple nominated vertices on the original start pack.

    Usage:
        with SiteSession(segments) as session:
            view = session.inspect(71, 2091, 552, host_diagonal=True)
            layer = session.overlay(view, 'ridge', diagnostic=True)

    At most three windings and 16 local comparisons are kept. Results returned
    to the host are detached. Every successful public query verifies all three
    source folders by content, even for cached results. Use the current view
    for overlays and re-inspect after cache eviction or a changed tear/diagonal flag.
    """
    def __init__(self, segments):
        self._root = Path(segments).absolute()
        self._indices = {}
        self._views = OrderedDict()
        self._closed = False

    def __enter__(self):
        self._open()
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self._indices.clear()
        self._views.clear()
        self._closed = True

    def _open(self):
        if self._closed:
            raise ValueError('Session closed. Open a fresh session.')

    def _grids(self, turn):
        needed = (turn, turn-1, turn+1)
        for n in list(self._indices):
            if n not in needed:
                del self._indices[n]
        for n in needed:
            if n not in self._indices:
                mesh = verified(self._root / f'w{n:03}')
                if mesh.scan != '20260102150214' or mesh.turn != n:
                    raise ValueError('Expected the v1.3 winding in its native frame')
                self._indices[n] = _RowIndex(mesh)
        return (self._indices[turn].grid, self._indices[turn-1], self._indices[turn+1])

    def _verify(self, turn):
        for n in (turn-1, turn, turn+1):
            folder = self._root / f'w{n:03}'
            if _hashes(folder) != MANIFEST['files'][folder.name]:
                raise ValueError(f'Changed source files in {folder.name}')
        _weights()

    def inspect(self, turn, row, column, *, tear=False, host_diagonal=False):
        """Pass tear=True for a known cut, host_diagonal=True for the host split."""
        self._open()
        key = _key(turn, row, column)
        if type(tear) is not bool or type(host_diagonal) is not bool:
            raise ValueError('tear and host_diagonal must be boolean')
        options = tear, host_diagonal
        cached = self._views.get(key)
        try:
            if cached is None or cached[0] != options:
                grids = self._grids(turn)
                cached = options, _inspect(*grids, (row, column), tear, host_diagonal)
            self._verify(turn)
        except (OSError, TypeError, KeyError, ValueError) as exc:
            self.close()
            raise ValueError(f'Inspection stopped and session closed. {exc}') from exc
        self._views[key] = cached
        self._views.move_to_end(key)
        if len(self._views) > 16:
            self._views.popitem(last=False)
        return deepcopy(cached[1])

    def overlay(self, view, method, *, diagnostic=False):
        """Build a temporary display layer. Never use diagnostics as edits."""
        self._open()
        if not isinstance(view, Review) or not isinstance(view.report, dict):
            raise ValueError('Expected an intact review')
        center = view.report.get('center_rc')
        if not isinstance(center, list) or len(center) != 2:
            raise ValueError('Missing centre coordinates')
        key = _key(view.report.get('turn'), *center)
        cached = self._views.get(key)
        if cached is None:
            raise ValueError('No current review. Inspect the site again.')
        original = cached[1]
        if (json.dumps(view.report, sort_keys=True, allow_nan=False) !=
                json.dumps(original.report, sort_keys=True, allow_nan=False)
                or not np.array_equal(view.original, original.original)
                or method not in original.previews
                or not np.array_equal(view.previews.get(method), original.previews[method])):
            raise ValueError('Changed, unavailable or stale preview. Inspect the site again.')
        try:
            target = self._grids(key[0])[0]
            self._verify(key[0])
        except (OSError, TypeError, KeyError, ValueError) as exc:
            self.close()
            raise ValueError(f'Overlay stopped and session closed. {exc}') from exc
        return _overlay(target, original, method, diagnostic=diagnostic)
