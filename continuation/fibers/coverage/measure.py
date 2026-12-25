"""Map local fiber support on a registered PHerc0139 extension. No evaluation labels."""
import argparse
import hashlib
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2])]
from ridge.trace import tracks

CELL = 47.46/9.362
OVER = 5
HALF = 16
BAND = 8
RADII = (3,6,9)


def extension(q,valid,known,target):
    """Isolate a rectangle containing the final eight seed columns and requested extension."""
    if (q.shape!=(*target.shape,3) or valid.shape!=target.shape or known.shape!=target.shape
            or any(m.dtype!=bool for m in (valid,known,target))):
        raise ValueError('bad input shapes or masks')
    r,c = np.where(target)
    n = int(np.ptp(r))+1
    i,j = int(r.min()),int(c.min())
    if (np.ptp(c)+1!=n or n*n!=len(r) or j<BAND or (known&target).any()
            or not known[i:i+n,j-BAND:j].all() or not valid[known].all()
            or (valid&~(known|target)).any() or not np.isfinite(q[valid]).all()
            or (q[valid]<=0).any()):
        raise ValueError('expected rightward extension, valid XYZ and intact approved band')
    sl = np.s_[i:i+n,j-BAND:j+n]
    return q[sl].astype(float),valid[sl].copy()


def geometry(q,v):
    # One-sided differences at boundaries and next to holes. Do not propagate unknown XYZ.
    def gradient(axis):
        dif = np.diff(q,axis=axis)
        left = np.take(v,range(v.shape[axis]-1),axis=axis)
        right = np.take(v,range(1,v.shape[axis]),axis=axis)
        dif[~(left&right)] = 0
        z = np.zeros_like(q)
        if axis==0:
            z[:-1]+=dif
            z[1:]+=dif
        else:
            z[:,:-1]+=dif
            z[:,1:]+=dif
        return z
    normal = np.cross(gradient(0),gradient(1))
    mag = np.linalg.norm(normal,axis=-1)
    usable = v & (mag>1e-7)
    normal[usable] /= mag[usable,None]
    return normal,usable


def expand(a):
    h,w = a.shape[:2]
    shape = ((h-1)*OVER+1,(w-1)*OVER+1)
    factor = tuple(n/i for i,n in zip(a.shape,shape))
    if a.ndim==2:
        return ndi.zoom(a,factor,order=1)
    return np.stack([ndi.zoom(v,factor,order=1) for v in np.moveaxis(a,-1,0)],-1)


def tube(field,q,v,normal,ok):
    from interpolate import Sampler
    sampler=Sampler(field,q[v])
    # Transform a sparse lattice to the native field. Trilinearly interpolate
    # through the +/-16-voxel volume in three slabs at -16, 0 and +16.
    h,w = q.shape[:2]
    shape = ((h-1)*OVER+1, (w-1)*OVER+1)
    live = expand((~ok).astype('f4'))<1e-5
    mask = np.zeros((shape[0],2*HALF+1,shape[1]),bool)
    def plane(t):
        xyz = np.zeros_like(q)
        xyz[ok] = field.to_field(q[ok]+t*normal[ok])
        return expand(xyz)[live]
    middle = plane(0)
    for sign in [-1,1]:
        outer = plane(sign*HALF)
        for t in range(int(sign==1),HALF+1):
            x = middle + (outer-middle)*(t/HALF)
            mask[:,HALF+sign*t,:][live] = sampler.sample_field(x)>=127.5
    return mask


def long_chains(mask):
    """Retain unsmoothed detector samples only. No synthetic samples across gaps."""
    points,ids = tracks(mask)
    if not len(points):
        return points,ids
    ix = np.argsort(ids,kind='stable')
    pts,ids=points[ix],ids[ix]
    starts=np.r_[0,1+np.flatnonzero(np.diff(ids))]
    ends=np.r_[starts[1:]-1,len(pts)-1]
    scale=np.array([CELL/OVER,1.,CELL/OVER])
    retained=np.linalg.norm((pts[starts]-pts[ends])*scale,axis=1)>=24
    use=np.repeat(retained,ends-starts+1)
    return pts[use],ids[use]


def trace_map(q,normal,v,pts,ids):
    """Union of neighborhoods. A sample must be close in both chart and XYZ space."""
    rr,d,cc=pts.T
    row,col=rr/OVER,cc/OVER
    depth=d-HALF
    seeded=np.unique(ids[((BAND-1-col)*CELL>=12)&(np.abs(depth)<=6)])
    linked=np.isin(ids,seeded)
    xyz=np.empty((len(row),3))
    uv=np.array([row,col])
    for k in range(3):
        xyz[:,k]=ndi.map_coordinates(q[...,k],uv,order=1)+depth*ndi.map_coordinates(normal[...,k],uv,order=1)
    dist=np.full(v.shape,np.inf)
    anchored=dist.copy()
    for dr in range(-2,3):
        for dc in range(-2,3):
            r=np.rint(row).astype(int)+dr
            c=np.rint(col).astype(int)+dc
            chart2=((r-row)**2+(c-col)**2)*CELL**2+depth**2
            idx=np.flatnonzero((r>=0)&(r<len(v))&(c>=BAND)&(c<v.shape[1])&(chart2<=max(RADII)**2))
            if len(idx)==0:
                continue
            idx=idx[v[r[idx],c[idx]]]
            a,b=r[idx],c[idx]
            spatial2=np.sum((xyz[idx]-q[a,b])**2,axis=1)
            limit=np.maximum(chart2[idx],spatial2)
            np.minimum.at(dist,(a,b),limit)
            take=linked[idx]
            np.minimum.at(anchored,(a[take],b[take]),limit[take])
    return dict(local2=dist[:,BAND:],seed2=anchored[:,BAND:])


def measure(q,v,field):
    normal,ok=geometry(q,v)
    mask=tube(field,q,v,normal,ok)
    pts,ids=long_chains(mask)
    maps=trace_map(q,normal,v,pts,ids)
    maps.update(valid=v[:,BAND:],usable=ok[:,BAND:],
                presence=mask[::OVER,HALF,OVER*BAND::OVER],paths=np.unique(ids).size)
    if not (maps['seed2']>=maps['local2']).all():
        raise ValueError('support masks inconsistent')
    return maps


def inputs(cases,pred,name):
    # The only case inputs are K and S, which describe the task itself.
    with np.load(cases/name/'arrays.npz',allow_pickle=False) as a:
        k,s=a['K'],a['S']
    with np.load(pred/(name+'.npz'),allow_pickle=False) as a:
        return extension(a['Q'],a['VQ'],k,s)


def run(cases,pred,name,out,field):
    q,v=inputs(cases,pred,name)
    digest=hashlib.sha256(q.tobytes()+v.tobytes()).hexdigest()
    maps=measure(q,v,field)
    out.mkdir(parents=True,exist_ok=True)
    with (out/(name+'.npz')).open('xb') as f:
        np.savez_compressed(f,**maps,geometry_sha256=digest)
    print(name,'done',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('cases','pred','cache','out'):
        p.add_argument(key,type=Path)
    p.add_argument('names',nargs='*')
    a=p.parse_args()
    from coverage_field import Field
    field=Field(a.cache)
    names=a.names or sorted(x.stem for x in a.pred.glob('*_extend_*.npz'))
    if not names:
        p.error('no input surfaces')
    for name in names:
        run(a.cases,a.pred,name,a.out,field)
