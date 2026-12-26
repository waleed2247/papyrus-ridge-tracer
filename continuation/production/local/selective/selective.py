"""Select a small set of review regions in a registered PHerc. 139 extension."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from coherent import smooth
from snap import profile
from repair import guarded


def choose(delta, known):
    """Rank excess coherent displacement energy in disjoint 40-cell regions."""
    if (delta.ndim != 2 or not np.isfinite(delta).all() or min(delta.shape) < 16
            or known < 8 or delta.shape[1]-known < 40 or (delta.shape[1]-known)%40
            or (delta.shape[0] > 40 and delta.shape[0]%40)
            or (delta[:, :known] != 0).any()):
        raise ValueError('expected a fixed checked strip and complete review tiles')
    h, w = delta.shape
    height = min(40,h)
    energy = np.maximum(abs(delta[:, known:])-.50, 0.)**2
    score = energy.reshape(h//height,height,(w-known)//40,40).mean((1,3))
    cap = score.size//4
    selected = np.zeros(score.shape, bool)
    for i in np.argsort(-score.ravel(), kind='stable')[:cap]:
        if score.flat[i] >= .025:
            selected.flat[i] = True
    active = np.zeros_like(delta, bool)
    active[:,known:] = selected.repeat(height,0).repeat(40,1)
    # Four-cell ramp inside the chosen region. No displacement leaks to a neighbour.
    fade = np.minimum(ndi.distance_transform_edt(active)/4., 1.)
    return selected, score, fade


def propose(q, known, sample):
    """No references, winding IDs, CT labels or prior scores enter this function."""
    if q.dtype != np.dtype('<f4') or not 8 <= known < q.shape[1]:
        raise ValueError('expected float32 XYZ and a checked left band')
    a,n = profile(q,sample)
    try:
        delta,bias = smooth(a,known)
    except ValueError as exc:
        if str(exc) != 'too few votes for bias calibration':
            raise
        delta,bias = np.zeros(q.shape[:2]),None
    selected,score,fade = choose(delta,known)
    candidate,it = guarded(q.astype(float), (fade*delta)[...,None]*n)
    d = np.linalg.norm(candidate.astype(float)-q,axis=2)
    if (d[fade==0].any() or d.max()>2 or not np.isfinite(d).all()
            or (candidate<=0).any()):
        raise ValueError('unsafe edit')
    return candidate,dict(selected=selected.tolist(),energy=score.tolist(),
                          guard_iterations=it,bias=bias,max_shift=float(d.max()))
