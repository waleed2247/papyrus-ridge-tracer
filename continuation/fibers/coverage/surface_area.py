"""Weight trace support by available predicted mesh area as a sensitivity check."""
import argparse
import hashlib
from pathlib import Path
import numpy as np

from cards import load, save
from measure import BAND, inputs


def vertex_area(q,v):
    """Allocate each valid triangle's area equally among its three vertices."""
    g=np.arange(v.size).reshape(v.shape)
    a,b,c,d=[x.ravel() for x in (g[:-1,:-1],g[:-1,1:],g[1:,:-1],g[1:,1:])]
    f=np.vstack([np.stack([a,b,d],axis=-1),np.stack([a,d,c],axis=-1)])
    f=f[v.ravel()[f].all(axis=1)]
    pts=q.reshape(-1,3)[f]*.009362
    area=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)*.5
    result=np.bincount(f.ravel(),weights=np.repeat(area/3.,3),minlength=v.size)
    return result.reshape(v.shape),len(f)


def row(path,cases,pred):
    v,_,l,s,_,digest=load(path)
    xyz,ok=inputs(cases,pred,path.stem)
    if hashlib.sha256(xyz.tobytes()+ok.tobytes()).hexdigest()!=digest:
        raise ValueError('surface changed')
    np.testing.assert_array_equal(v,ok[:,BAND:])
    weights,n=vertex_area(xyz[:,BAND:],v)
    a=weights.sum()
    b=weights[l<=36].sum()
    c=weights[s<=36].sum()
    return dict(case=path.stem,possible_faces=2*(len(v)-1)**2,faces=n,
                available_mm2=round(a,6),near_mm2=round(b,6),seed_mm2=round(c,6),
                near_percent=round(100*b/a,4) if a else '',
                seed_percent=round(100*c/a,4) if a else '')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('cases','pred','maps','out'):
        cli.add_argument(k,type=Path)
    a=cli.parse_args()
    save([row(x,a.cases,a.pred) for x in sorted(a.maps.glob('*.npz'))],a.out)
