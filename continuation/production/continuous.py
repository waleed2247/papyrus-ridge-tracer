"""CT-only growth w056-w058 from 320 x 40 approved strips. No restart."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import edge

CASES = [f'0139_w0{wind}__07_extend_side_k40_s320__L{pos}'
         for wind,pos in [(56,0),(57,0),(57,1),(58,0),(58,1)]]


def emit(dest,name,k,s,b,p,v):
    if (p.shape!=(320,320,3) or v.shape!=(320,320) or v.dtype!=bool
            or not np.isfinite(p[v]).all() or not (p[v]>0).all()):
        raise ValueError('wrong extension')
    q=np.full(k.shape+(3,),-1.,dtype='<f4')
    q[k]=b.reshape(-1,3)
    q[s]=p.reshape(-1,3)
    valid=k.copy()
    valid[s]=v.ravel()
    q[~valid]=-1
    with (dest/(name+'.npz')).open('xb') as f:
        np.savez_compressed(f,Q=q,VQ=valid)
    print(dest.name,name,int(v.sum()),hashlib.sha256(q.tobytes()).hexdigest(),flush=True)


def main():
    cli=ArgumentParser(description=__doc__)
    for a in ('cases','ct','pins','dest'):
        cli.add_argument(a,type=Path)
    cli.add_argument('--transport',action='store_true')
    a=cli.parse_args()
    pins=json.loads(a.pins.read_bytes())
    if sorted(p.name for p in a.cases.glob('*_extend_*_s320__*'))!=CASES:
        raise ValueError('unexpected inventory')
    for method in (['transport'] if a.transport else ['pilot','wide']):
        (a.dest/method).mkdir(parents=True)
    for name in CASES:
        b,k,s=edge.approved(a.cases/name)
        if b.shape!=(320,40,3):
            raise ValueError('wrong strip')
        ct,lo,factor=edge.volume(a.ct,b,pins)
        if a.transport:
            from transport import solve
            p,v=solve(b,ct,lo,factor)
            emit(a.dest/'transport',name,k,s,b,p,v)
        else:
            f,_,n=edge.frame(b)
            fields=edge.tensors(ct,f,n)
            pilot,ok=edge.march(b[:,:-8],8,fields,lo,factor,f,n)
            err=np.linalg.norm(pilot[:,:,-1]-b[None,:,-1],axis=-1).mean(axis=1)
            err[~ok.all(axis=(1,2))]=np.inf
            if not np.isfinite(err).any():
                raise ValueError('invalid pilot')
            paths,valid=edge.march(b,len(b),fields,lo,factor,f,n)
            for key,i in [('pilot',int(np.argmin(err))),('wide',3)]:
                emit(a.dest/key,name,k,s,b,paths[i],valid[i])
            del fields
        del ct


if __name__=='__main__':
    main()
