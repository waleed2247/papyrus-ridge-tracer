"""Secondary analysis only. Smooth the supported residual over one GrowPatch step."""
import numpy as np
from scipy.ndimage import gaussian_filter
from snap import OFFSETS, profile


def smooth(a,known):
    active=a>=.5
    count=(~active[...,:-1]&active[...,1:]).sum(axis=2)
    good=(count==1)&~active[...,0]&~active[...,-1]&(active.sum(2)>=2)
    mass=a*active
    center=(mass@OFFSETS)/np.maximum(mass.sum(2),1e-12)
    good &= abs(center)<=4.
    votes=good[:,:known]
    if votes.sum()<100:
        raise ValueError('too few votes for bias calibration')
    bias=np.median(center[:,:known][votes])
    # 20 native voxels per GrowPatch cell, about 4 registered vertices.
    # Shrink toward no change when valid profile density is low. Smooth
    # through gaps rather than cutting the displacement to zero at their edges.
    weight=gaussian_filter(good.astype(float),4.)
    delta=gaussian_filter(good*(center-bias),4.)/(weight+.2)
    delta*=np.clip((np.arange(a.shape[1])-known+1)/4.,0.,1.)[None]
    return np.clip(delta,-1.999,1.999),float(bias)


def coherent(q,known,sample):
    if not 0<known<q.shape[1]:
        raise ValueError('unknown band width')
    a,n=profile(q,sample)
    delta,bias=smooth(a,known)
    out=(q+delta[...,None]*n).astype('<f4')
    if (not np.array_equal(out[:,:known],q[:,:known]) or
            np.linalg.norm(out.astype(float)-q,axis=2).max()>2):
        raise ValueError('moved seed or exceeded update budget')
    return out,bias
