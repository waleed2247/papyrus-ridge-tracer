"""Retrospective divergence warning for paired CT-only and refined patch maps."""
import numpy as np

GAP = 6.
STEPS = 8
WIDTH = 3


def first_rectangle(mask, width=WIDTH):
    """Zero-based completion row and leftmost column, or None. Input is test rows only."""
    if mask.ndim != 2 or width<1:
        raise ValueError('Expected a two-dimensional array and positive width')
    if mask.shape[0]<STEPS or mask.shape[1]<width:
        return None
    prior = np.lib.stride_tricks.sliding_window_view(mask, STEPS, axis=0).all(-1)
    runs = np.lib.stride_tricks.sliding_window_view(prior, width, axis=1).all(-1)
    if not runs.any():
        return None
    i,j = np.unravel_index(runs.argmax(), runs.shape)
    return int(i)+STEPS-1,int(j)


def warning(ct, refined, axis, band=24):
    """Read only the two final ZX depth maps, marching axis and seed-band width."""
    if (axis not in ('x','z') or ct.ndim != 2 or refined.shape != ct.shape
            or not np.isfinite(ct).all() or not np.isfinite(refined).all()):
        raise ValueError('Expected paired finite ZX depth arrays and axis x or z')
    ct,refined = (ct,refined) if axis=='z' else (ct.T,refined.T)
    if not 0 <= band < len(ct) or not np.array_equal(ct[:band], refined[:band]):
        raise ValueError('Inconsistent seed band')
    result = first_rectangle(abs(ct[band:].astype(float)-refined[band:]) >= GAP)
    if result is None:
        return None
    end, column = result
    return dict(end_row=end+band, start_row=end+band-STEPS+1, column=column)
