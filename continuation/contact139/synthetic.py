"""Oblique bent layers, no real scan or point file required. Exercise both resolutions."""
import numpy as np
from surface import model, R

SEED = np.array([810.,952.,900.])


def depth(x,y,z):
    return z-.21*x+.13*y-.00044*x*x+.00008*x*y


def volume(f):
    k=320//f
    lo = SEED[::-1].astype(int)//f-k
    z,y,x = (f*np.arange(-k,k+1)+(f-1)/2 for _ in range(3))
    x = x[None,:].astype('f4')
    y = y[:,None].astype('f4')
    d = depth(x,y,0.)
    result = np.empty((len(z),len(y),x.shape[1]),np.uint8)
    for i,v in enumerate(z):
        result[i] = np.rint(110+68*np.cos(2*np.pi*(v+d)/15.)+2*np.cos(x/3.+y/5.))
    return result,lo,f


if __name__=='__main__':
    xyz,stats = model(SEED,volume(2),volume(1))
    valid = (xyz>0).all(-1)
    assert np.array_equal(xyz[R,R],SEED)
    assert np.all(xyz[~valid]==-1)
    assert valid.sum()>10000
    err = np.abs(depth(*(xyz[valid]-SEED).T))
    print('absolute depth error in voxels (50%,95%,max)',np.quantile(err,[.5,.95,1]))
    if np.quantile(err,.95)>2 or err.max()>6:
        raise ValueError('Synthetic recovery failed')
    print(stats)
