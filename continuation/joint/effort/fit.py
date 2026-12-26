"""Apply the released CT solvers to new seeds. Never pass the target half to a solver."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from policy import HERE,load,write
from fresh import CELL,digest,prior_pins
from replay import edge,candidate


def fit_one(args):
    work,out,r,pins=args
    name=r['case']
    b,k,s=edge.approved(work/'f'/name)
    if (b.shape!=(40,40,3) or k.shape!=(40,80) or not k[:,:40].all() or not s[:,40:].all()
            or digest(b.astype('<f4').tobytes())!=r['start_sha256']):
        raise ValueError('seed mismatch')
    ct,lo,factor=edge.volume(work/'ct',b,pins)
    edge.CELL=CELL
    f,_,n=edge.frame(b)
    t=edge.tensors(ct,f,n)
    offers,ok=edge.march(b[:,:-8],8,t,lo,factor,f,n)
    e=np.linalg.norm(offers[:,:,-1]-b[None,:,-1],axis=-1).mean(axis=1)
    e[~ok.all(axis=(1,2))]=np.inf
    choice=int(np.argmin(e))
    offers,ok=edge.march(b,40,t,lo,factor,f,n)
    available={}
    if np.isfinite(e[choice]) and ok[choice].all():
        available['pilot']=offers[choice]
    if ok[3].all():
        available['wide']=offers[3]
    try:
        available['joint']=candidate.solve(b,ct,lo,factor)
    except ValueError as err:
        if str(err) not in ('growth outside CT tensor crop','no CT gradient support'):
            raise
    if not available:
        raise RuntimeError('no usable proposal for '+name)
    row=dict(group='f',patch=name)
    fits={}
    fallback=next(iter(available.values()))
    for key in ('pilot','wide','joint'):
        row[key+'_refused']=int(key not in available)
        q=np.concatenate([b,available.get(key,fallback)],axis=1).astype('<f4')
        if q.shape!=(40,80,3) or not np.isfinite(q).all() or not (q>0).all():
            raise ValueError('invalid output')
        fits[key]=q
        row[key]=digest(q.tobytes())
    np.savez(out/(name+'.npz'),**fits)
    return row


def run(work,out,jobs):
    pins=prior_pins()
    if digest((work/'ct/1_.zarray').read_bytes())!=pins['1_.zarray']:
        raise ValueError('CT header mismatch')
    if (work/'f/manifest.csv').read_bytes()!=(HERE/'fresh.csv').read_bytes():
        raise ValueError('different cases')
    out.mkdir()
    todo=[(work,out,r,pins) for r in load(HERE/'fresh.csv')]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        records=[]
        for item in pool.map(fit_one,todo):
            print(item['patch'],flush=True)
            records.append(item)
    write(out/'predictions.csv',records)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    a=p.parse_args()
    run(a.work.resolve(),a.out.resolve(),a.jobs)
