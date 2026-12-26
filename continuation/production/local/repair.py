"""Propose a local edit near a checked strip using two separate CT forecasts.

All arguments are co-registered XYZ arrays in scan voxels. No score, guide,
winding index, reference, label, benchmark identifier or file is read here.
"""
import numpy as np
from scipy import ndimage as ndi


def dot(a,b):
    return np.sum(a*b,axis=-1)


def mesh(q):
    a,b,c,d=q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]
    u=np.stack([b-a,c-a],2)
    v=np.stack([c-a,d-a],2)
    return np.cross(u,v),dot(u,u),dot(u,v),dot(v,v)


def unsafe(old,proposed):
    """Flag incident vertices for smoothing a failed local geometry check."""
    m,x,y,z=old
    n,a,b,c=mesh(proposed)
    # Both Gnew - 0.25 Gold and 4 Gold - Gnew must be positive definite.
    # These are bounds on squared principal stretch in any tangent direction.
    def pd(u,v,w):
        return (u>0)&(u*w>v*v)
    ok=(dot(n,m)>0)&pd(a-.25*x,b-.25*y,c-.25*z)&pd(4*x-a,4*y-b,4*z-c)
    ok &= (dot(n,n)>1.e-16)&(dot(m,m)>1.e-16)
    bad=~ok.all(2)
    def folds(q):
        l,r=q[:,:,0],q[:,:,1]
        return (dot(l,r)<=0,dot(l[:,1:],r[:,:-1])<=0,dot(l[:-1],r[1:])<=0)
    f,g,h=[new & ~prior for new,prior in zip(folds(n),folds(m))]
    bad |= f
    bad[:,1:] |= g
    bad[:,:-1] |= g
    bad[1:] |= h
    bad[:-1] |= h
    return ndi.maximum_filter(np.pad(bad,((0,1),(0,1))),2,mode='constant')


def guarded(q,shift):
    """Reduce locally around geometric violations. Refuse unresolved edits."""
    old=mesh(q)
    scale=np.ones(q.shape[:2])
    for i in range(21):
        out=(q+scale[...,None]*shift).astype('<f4')
        bad=unsafe(old,out.astype(float))
        bad &= (out!=q).any(-1)
        if not bad.any() and (out>0).all():
            return out,i
        if not bad.any():
            break
        # Halve flagged shifts. Attenuate smoothly within eight grid steps.
        distance=ndi.distance_transform_edt(~bad)
        scale*=1-.5*np.maximum(1-distance/8,0)**2
    return q.astype('<f4'),-1


def proposal(smooth,wide,transport,known=40,spacing=13*9.4/9.362):
    """Uniform 47.46 micrometer grids. CT holes must be complete -1 triples."""
    inputs=(smooth,wide,transport)
    if (any(x.shape!=smooth.shape or x.dtype!=np.dtype('<f4') or not np.isfinite(x).all()
            for x in inputs) or smooth.ndim!=3 or smooth.shape[-1]!=3 or
            not isinstance(known,int) or known<8 or smooth.shape[1]<known+20 or
            smooth.shape[0]<11 or not np.isfinite(spacing) or spacing<=0):
        raise ValueError('expected matched float32 grids and a checked left band')
    if not (smooth>0).all():
        raise ValueError('missing base geometry')
    for x in (wide,transport):
        if not np.array_equal(x[:,:known],smooth[:,:known]):
            raise ValueError('mismatched seeds')
        if not ((x>0).all(-1)|(x==-1).all(-1)).all():
            raise ValueError('partial CT coordinates')

    # Three fixed columns on either side keep the seam and its faces inside
    # the geometry check. Only a finite prefix can receive displacement.
    stop=min(smooth.shape[1],known+99)
    start=known-3
    base,w,t=[x[:,start:stop].astype(float) for x in inputs]
    good=(w>0).all(-1)&(t>0).all(-1)
    good=ndi.minimum_filter(good,3,mode='nearest')
    ct=(w+t)*.5
    n=np.cross(*np.gradient(ct,axis=(0,1)))
    size=np.linalg.norm(n,axis=2)
    good &= size>1.e-6
    n/=np.maximum(size,1.e-6)[...,None]
    # A common signed normal removes most tangential reparameterization.
    delta=dot(ct-base,n)
    mismatch=np.abs(dot(w-t,n))
    half=spacing/2
    j=np.arange(base.shape[1])[None,:]-3
    agree=good&(j>=0)&(j<96)&(mismatch<.60*half)
    accepted=np.zeros_like(good)
    seeds=np.zeros_like(good)
    for sign in (-1,1):
        d=sign*delta
        voters=agree&(d>=half)
        # A majority within a complete 11 by 11 block. Centers lie 5..15
        # columns beyond the seam. Never extrapolate a partial voting block.
        majority=ndi.uniform_filter(voters.astype(float),11,mode='constant')>.5
        i=np.arange(base.shape[0])[:,None]
        roots=majority&voters&(j>=5)&(j<=15)&(j+5<base.shape[1]-3)&(i>=5)&(i+5<len(base))
        seeds |= roots
        support=agree&(d>.50*half)
        accepted |= ndi.binary_propagation(roots,structure=np.ones((3,3),bool),mask=support)

    def blur(a):
        return ndi.gaussian_filter(a,(3.,2.),mode='nearest')
    density=blur(accepted.astype(float))
    displacement=np.clip(delta,-2*spacing,2*spacing)[...,None]*n
    avg=np.stack([blur(accepted*c) for c in displacement.transpose(2,0,1)],axis=-1)
    avg/=np.maximum(density,.01)[...,None]
    # Density weighting, entrance and exit tapers. Keep unsupported points
    # with missing predictors fixed even if a neighbor voted.
    weight=np.clip((density-.05)/.70,0,1)*good
    weight*=np.clip((j+1)/4,0,1)*np.clip((95-j)/32,0,1)
    candidate,steps=guarded(base,avg*weight[...,None])
    result=smooth.copy()
    result[:,start:stop]=candidate
    dist=np.linalg.norm(result.astype(float)-smooth,axis=-1)
    if (not np.array_equal(result[:,:known],smooth[:,:known]) or
            not np.array_equal(result[:,known+96:],smooth[:,known+96:]) or
            not np.isfinite(result).all() or dist.max()>2*spacing+.002):
        raise ValueError('invalid local edit')
    return result,dict(roots=int(seeds.sum()),support=int(accepted.sum()),
           guard_steps=steps,changed=int((dist>0).sum()),max_shift=round(float(dist.max()),8))
