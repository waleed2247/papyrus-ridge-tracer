"""CT-guided candidate from two checked rings. No interior reference required."""
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d, convolve
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import ct_sample as ct
from surface import INSIDE, complete
from propose import weights, safety

DEPTH=np.arange(-144,145,8,dtype=float)
KERNEL=np.array([[0,.1,0],[.1,.6,.1],[0,.1,0]])
INNER=(np.maximum(*abs(np.indices((11,11))-5))==4)


def unit(x):
    norm=np.linalg.norm(x,axis=-1,keepdims=True)
    if not np.isfinite(norm).all() or norm.min()<1e-8:
        raise ValueError('degenerate tangent')
    return x/norm


def frame(q):
    a,b=np.gradient(q.astype(float),axis=(0,1))
    return unit(np.cross(a,b)),unit(a),unit(b)


def trace(q,scroll,cache):
    n,a,b=frame(q)
    u=np.stack([0*a,36*a,-36*a,36*b,-36*b],axis=-2)
    loc=q[:,:,None,None,:]+(DEPTH[None,None,:,None,None]*n[:,:,None,None,:]
                             +u[:,:,None,:,:])/ct.PITCH_UM[scroll]
    return ct.sample(scroll,loc,cache),n


def boundary(q,v,pitch,lo,hi):
    """All CT features here are on the 72 observed vertices."""
    weak=(~INSIDE)&(v[:,:,15:22].max(-1)<.28)
    a=weak[1:-1,1:-1]
    side=np.r_[a[0],a[1:-1,-1],a[-1,::-1],a[-2:0:-1,0]]
    run=longest=0
    for gap in np.tile(side,2):
        run=run+1 if gap else 0
        longest=min(32,max(longest,run))
    bend=np.vstack([np.diff(x.astype(float),n=2,axis=0)
        for j in (0,1,-2,-1) for x in (q[j],q[:,j])])
    curvature=float(np.percentile(np.linalg.norm(bend,axis=-1)*pitch,90))
    reasons=[]
    if hi-lo<30:reasons.append('low_rim_contrast')
    if weak.sum()>=12:reasons.append('sparse_rim_support')
    if longest>=3:reasons.append('gap_on_inner_ring')
    if curvature>50:reasons.append('abrupt_rim_bending')
    return dict(weak_rc=np.argwhere(weak).tolist(),weak_count=int(weak.sum()),
        inner_run=longest,bend90_um=curvature,contrast_window=[float(lo),float(hi)],
        rim_flags=reasons,flags=reasons.copy())


def adjust(q,raw,n,pitch):
    if raw.shape!=(11,11,37,5) or not np.isfinite(raw).all():
        raise ValueError('incomplete CT')
    v=raw.astype(float).mean(-1)
    lo,hi=np.percentile(v[~INSIDE],[10,90])
    v=gaussian_filter1d(np.clip((v-lo)/max(25,hi-lo),0,1),1.25,axis=-1)
    report=boundary(q,v,pitch,lo,hi)
    # Seek nearby material while preserving the typical offset of the rim.
    z=DEPTH[10:27]
    w=np.exp(3*v[:,:,10:27]-.5*(z/27)**2)
    pull=(z*w).sum(-1)/w.sum(-1)
    bias=float(np.median(pull[~INSIDE]))
    pull-=.75*bias
    gain=np.clip((.88-v[:,:,18])/.55,.23,1.)
    delta=np.where(INSIDE,.8*gain*pull,0.)
    shift=np.where(INSIDE,np.clip(convolve(delta,KERNEL,mode='constant'),-20,20),0.)
    out=(q.astype(float)+n*shift[...,None]/pitch).astype(np.float32)
    if not np.array_equal(out[~INSIDE],q[~INSIDE]) or not np.isfinite(out).all():
        raise ValueError('invalid or changed rim')
    for tag,grid in [('base',q),('aligned',out)]:
        try:
            safety(grid,pitch)
        except ValueError as e:
            report['flags'].append(tag+': '+str(e))
    report.update(offset_um=bias,mean_abs_shift_um=float(abs(shift[INSIDE]).mean()),
                  max_abs_shift_um=float(abs(shift).max()))
    return out,report


def predict(tile,scroll,cache):
    """Raw research pair. A nonempty report['flags'] prohibits operator export."""
    if scroll not in ct.PITCH_UM or np.shape(tile)!=(11,11,3):
        raise ValueError('unknown scan or wrong grid')
    masked=np.full((11,11,3),-1,dtype='f')
    masked[~INSIDE]=np.asarray(tile)[~INSIDE]
    base=complete(masked[None],weights(False))[0]
    raw,n=trace(base,scroll,cache)
    moved,report=adjust(base,raw,n,ct.PITCH_UM[scroll])
    return base,moved,report
