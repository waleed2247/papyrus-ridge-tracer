"""Find isolated missing components. Fill only -1 vertices in a checked 11x11 window."""
import numpy as np
from scipy.ndimage import label, find_objects
from surface import OP, INSIDE


def inventory(valid):
    """All 8-connected missing components in row-major label order, including refusals."""
    lab, n = label(~valid, structure=np.ones((3, 3)))
    counts = np.bincount(lab.ravel())
    for k, (a, b) in enumerate(find_objects(lab), 1):
        r, c = (a.start+a.stop-1)//2, (b.start+b.stop-1)//2
        reason = 'candidate'
        if a.start == 0 or b.start == 0 or a.stop == len(lab) or b.stop == lab.shape[1]:
            reason = 'open-edge'
        elif max(a.stop-a.start, b.stop-b.start) > 7:
            reason = 'too-large'
        elif min(r,c) < 5 or r+5 >= len(lab) or c+5 >= lab.shape[1]:
            reason = 'near-edge'
        else:
            t = lab[r-5:r+6, c-5:c+6]
            if ((t != 0) & (t != k)).any():
                reason = 'other-gap'
        yield dict(component=k, row=r, col=c, missing=int(counts[k]), status=reason)


def constrain(tile, prior):
    """Minimum bending correction to the Ridge prior, with every known vertex fixed."""
    x = np.asarray(tile, dtype=np.float32)
    miss = (x == -1).all(axis=-1)
    if not miss.any() or (miss & ~INSIDE).any() or not (x[~miss] >= 0).all():
        raise ValueError('Need a gap inside two intact rings')
    if label(miss, structure=np.ones((3,3)))[1] != 1:
        raise ValueError('Multiple gaps in one window')
    d = np.vstack([np.diff(OP, 2, axis=i).reshape(-1,121) for i in (0,1)] +
                  [np.sqrt(2)*np.diff(np.diff(OP,axis=0),axis=1).reshape(-1,121)])
    # Correct only the unknown entries. The residual is fixed at each observed point.
    residual = x[~miss].astype(float) - prior[~miss]
    free = miss.ravel()
    update, _, rank, _ = np.linalg.lstsq(d[:,free], -(d[:,~free] @ residual), rcond=None)
    if rank != int(miss.sum()):
        raise ValueError('Underdetermined gap')
    out = x.copy()
    out[miss] = prior[miss].astype(float) + update
    return out


def known_edges(tile, pitch):
    """Min and max between valid neighbours. No inferred coordinate enters this test."""
    a = np.where(tile >= 0, tile.astype(float), np.nan)
    edges = np.concatenate([np.linalg.norm(np.diff(a,axis=i),axis=-1).ravel()
                            for i in (0,1)]) * pitch
    return float(np.nanmin(edges)), float(np.nanmax(edges))
