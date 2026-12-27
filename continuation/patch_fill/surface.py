"""Interpolate 7x7 interior XYZ vertices from a two-cell ring on a square grid."""
import numpy as np

R,C = np.indices((11,11))
INSIDE = (abs(R-5)<=3)&(abs(C-5)<=3)
DESIGN = np.stack((np.ones_like(R),R-5,C-5),axis=-1).astype(float)
OP = np.eye(121).reshape(11,11,121)


def known(guide):
    keep = ~INSIDE
    keep[5,5] = bool(guide)
    return keep


def solution(guide, method='bend'):
    keep=known(guide).ravel()
    if method=='harmonic':
        a=(4*OP[1:-1,1:-1]-OP[:-2,1:-1]-OP[2:,1:-1]-OP[1:-1,:-2]-OP[1:-1,2:])
        a=a[~known(guide)[1:-1,1:-1]]
    elif method=='bend':
        a=np.vstack([np.diff(OP,2,axis=i).reshape(-1,121) for i in (0,1)]+[
            np.sqrt(2)*np.diff(np.diff(OP,axis=0),axis=1).reshape(-1,121)])
    else:
        raise ValueError('unknown solver')
    l=a[:,~keep]
    return np.linalg.solve(l.T@l,-l.T@a[:,keep])


def train(tiles,guide):
    """Fit only from training segments. Map is translation and rotation equivariant."""
    keep=known(guide)
    u=DESIGN[keep]
    remove_plane=np.eye(len(u))-u@np.linalg.pinv(u)
    prior=solution(guide)
    gram=np.zeros((len(u),len(u)))
    cross=np.zeros((len(u),len(prior)))
    for a in (1,-1):
        for b in (1,-1):
            view=tiles[:,::a,::b,:].astype(float)
            rim=view[:,keep]
            f=(remove_plane@rim).transpose(0,2,1).reshape(-1,len(u))
            target=(view[:,~keep]-prior@rim).transpose(0,2,1).reshape(-1,len(prior))
            gram+=f.T@f
            cross+=f.T@target
    alpha=.002*np.trace(gram)/len(u)
    weights=prior+np.linalg.solve(gram+alpha*np.eye(len(u)),cross).T@remove_plane
    if not np.allclose(weights@u,DESIGN[~keep],rtol=0,atol=1e-9):
        raise ValueError('failed affine preservation')
    return weights


def complete(tiles,weights,guide=False):
    """Uses supplied rim only, and (5,5) only if guide=True. Output float32."""
    keep=known(guide)
    tiles=np.asarray(tiles)
    if tiles.ndim!=4 or tiles.shape[1:]!=(11,11,3):
        raise ValueError('expected Nx11x11x3')
    rim=tiles[:,keep].astype(float)
    if not np.isfinite(rim).all() or (rim<0).any():
        raise ValueError('unknown point in checked rim or guide')
    if weights.shape!=(int((~keep).sum()),int(keep.sum())):
        raise ValueError('wrong weight matrix')
    out=np.empty_like(tiles,dtype=np.float32)
    out[:,keep]=rim
    out[:,~keep]=weights@rim
    if not np.isfinite(out).all():
        raise ValueError('nonfinite predicted point')
    return out
