"""Reference geometry used only at evaluation time. Units are square millimeters."""
import numpy as np
from scipy.ndimage import label

PITCH_MM = .009596


def quad_mask(v):
    return v[1:,1:] & v[1:,:-1] & v[:-1,1:] & v[:-1,:-1]


def eligible():
    mask = np.ones((40,40),bool)
    mask[15:26,24:35] = False
    return mask


def weights(ref):
    grid = np.asarray(ref,dtype=float)[:,40:]
    if grid.shape!=(40,40,3) or not np.isfinite(grid).all():
        raise ValueError('invalid reference')
    a,b,c,d = grid[:-1,:-1],grid[1:,:-1],grid[1:,1:],grid[:-1,1:]
    def triangle(x,y):
        return np.linalg.norm(np.cross(x-a,y-a),axis=2)/2
    w = (triangle(b,c)+triangle(c,d))*PITCH_MM**2
    if not (w>0).all():
        raise ValueError('degenerate reference quads')
    return w


def measure(w,bad):
    if w.shape!=(39,39) or bad.shape!=(40,40) or bad.dtype!=bool:
        raise ValueError('wrong mask shape or type')
    use=eligible()
    valid=quad_mask(use & ~bad)
    islands,_=label(valid)
    edge=np.unique(islands[:,0])
    connected=np.isin(islands,edge[edge>0])
    return (round(float(w[connected].sum()),9), int((bad & use).sum()))


def denominator(w):
    return round(float(w[quad_mask(eligible())].sum()),9)
