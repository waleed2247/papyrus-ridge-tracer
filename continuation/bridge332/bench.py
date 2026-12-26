"""Make endpoint-only jobs, predict without labels, then score in a separate process."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

import acquire
from bridge import grid,frame,predict,solve,walk,write_mesh,Z,HALF,UM
import volume

HERE=Path(__file__).parent
METHODS=['line','walk','brightness','bridge']

def arc(p):
    return np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=-1))]

def at(p,d,s):
    return np.stack([np.interp(s,d,x) for x in p.T],axis=-1)

def truth(folder):
    for j,(path,digest) in enumerate(acquire.sources(folder),1):
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError('changed reference')
        parts=json.loads(raw)['line_points']
        p=np.array([x['position'] if isinstance(x,dict) else x for x in parts],float)
        if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all():
            raise ValueError('malformed reference')
        d=arc(p)
        for label,offset in zip('CAB',[0,-1668,1668]):
            m=d[-1]/2+offset
            if m<500 or m+500>d[-1]:
                continue
            ends=at(p,d,[m-500,m+500])
            middle=p[(d>m-500)&(d<m+500)]
            yield f'L{j:02}{label}',np.vstack((ends[0],middle,ends[1]))

def make(folder,path):
    pairs={k:p[[0,-1]].tolist() for k,p in truth(folder)}
    if sha256((HERE/'regions.csv').read_bytes()).hexdigest()!='d634fc2f636cd555da62fe8615125235571c8de12ed61824859393d1e85d1837':
        raise ValueError('changed list')
    for r in csv.DictReader((HERE/'regions.csv').open()):
        pairs[r['site']]=[[float(r[p+'_'+k]) for k in 'xyz'] for p in ('left','right')]
    with path.open('x') as f:
        json.dump(pairs,f,sort_keys=True)
    print(len(pairs),'endpoint pairs')

def generate(path,cache,out,mode,workers):
    pairs={k:p for k,p in json.loads(path.read_text()).items() if k.startswith(mode)}
    assert pairs and all(k.isalnum() for k in pairs)
    tasks=set()
    skipped={}
    for k,p in pairs.items():
        try:
            frame(p)
        except ValueError as exc:
            skipped[k]=str(exc)
            continue
        tasks.update(volume.keys(grid(p)))
    print(len(pairs),'sites',len(tasks),'chunks',len(skipped),'unsupported',flush=True)
    pins=volume.preload(cache,tasks,workers)
    out.mkdir(parents=True)
    (out/'pins.json').write_text(json.dumps(pins,sort_keys=True))
    timing=0
    for k,p in pairs.items():
        if k in skipped:
            continue
        b,v,w=frame(p)
        ct=volume.sample(cache,grid(p),pins)
        t=time.perf_counter()
        g,valid,stable=predict(ct,p)
        timing+=time.perf_counter()-t
        view=gaussian_filter1d(ct,1.25,axis=0)[Z]
        def xyz(y):
            return b[::2]+4*(y-HALF)[:,None]*v
        line=b[::2]
        old=xyz(walk(view))
        bright=xyz(solve(view,False))
        np.savez(out/(k+'.npz'),line=line,walk=old,brightness=bright,bridge=g[Z//2],
                 surface=g,valid=valid,stable=stable,pair=p,view=view)
        if valid:
            write_mesh(out/(k+'.tifxyz'),g)
    (out/'skipped.json').write_text(json.dumps(skipped,sort_keys=True))
    print('predict seconds',timing)
    lock(out,False)

def lock(out,check):
    files={p.name:sha256(p.read_bytes()).hexdigest() for p in out.glob('*.npz')}
    for name in ['skipped.json','pins.json']:
        files[name]=sha256((out/name).read_bytes()).hexdigest()
    raw=json.dumps(files,sort_keys=True).encode()
    if check:
        if raw!=(out/'lock.json').read_bytes():
            raise ValueError('prediction set changed')
    else:
        with (out/'lock.json').open('xb') as f:
            f.write(raw)
    print('prediction manifest',sha256(raw).hexdigest())

def densify(p):
    d=arc(p)
    return at(p,d,np.linspace(0,d[-1],int(np.ceil(d[-1]))+1))

def error(ref,p):
    a,b=densify(ref),densify(p)
    miss=cKDTree(b).query(a)[0]*UM
    excess=cKDTree(a).query(b)[0]*UM
    return max(miss.max(),excess.max()),(miss.mean()+excess.mean())/2

def score(folder,out,target):
    lock(out,True)
    rows=[]
    skipped=json.loads((out/'skipped.json').read_text())
    for k,ref in truth(folder):
        row=dict(site=k,valid=0,stable=0)
        if k not in skipped:
            with np.load(out/(k+'.npz')) as data:
                if not np.array_equal(ref[[0,-1]],data['pair']):
                    raise ValueError('wrong case')
                row.update(valid=int(data['valid']),stable=int(data['stable']))
                for method in METHODS:
                    mx,ma=error(ref,data[method])
                    row[method+'_max_um']=round(float(mx),4)
                    row[method+'_mean_um']=round(float(ma),4)
                    row[method+'_ok']=int(mx<=38 and (method!='bridge' or row['valid']))
        else:
            for method in METHODS:
                row.update({method+'_max_um':'',method+'_mean_um':'',method+'_ok':0})
        rows.append(row)
    with target.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('total',len(rows),'successful',[(m,sum(r[m+'_ok'] for r in rows)) for m in METHODS])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(required=True)
    for name,func,args in [('make',make,'folder path'),('generate',generate,'path cache out'),('score',score,'folder out target')]:
        op=sub.add_parser(name)
        for arg in args.split():
            op.add_argument(arg,type=Path)
        if name=='generate':
            op.add_argument('--mode',choices=['L','R'],required=True)
            op.add_argument('--workers',type=int,default=12)
        op.set_defaults(run=func)
    options=vars(parser.parse_args())
    options.pop('run')(**options)
