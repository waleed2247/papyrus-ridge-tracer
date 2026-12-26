"""Secondary fixed budget. Exactly one extra reference anchor per window."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
from pathlib import Path
import json
from hashlib import sha256

import numpy as np
from scipy.ndimage import gaussian_filter1d
from bench import truth,at,arc,frame,grid,predict,solve,walk,error,METHODS,Z,HALF
import volume

def inputs(folder,file):
    pairs={}
    for k,p in truth(folder):
        mid=at(p,arc(p),[500])[0]
        pairs[k+'1']=[p[0].tolist(),mid.tolist()]
        pairs[k+'2']=[mid.tolist(),p[-1].tolist()]
    with file.open('x') as f:
        json.dump(pairs,f,sort_keys=True)

def generate(file,cache,out):
    pairs=json.loads(file.read_text())
    work=set()
    for k,p in pairs.items():
        try:
            frame(p)
        except ValueError:
            continue
        work.update(volume.keys(grid(p)))
    print('required chunks',len(work),flush=True)
    pins=volume.preload(cache,work)
    out.mkdir(parents=True)
    (out/'pins.json').write_text(json.dumps(pins,sort_keys=True))
    for k,p in pairs.items():
        try:
            b,v,w=frame(p)
        except ValueError:
            (out/(k+'.skip')).write_text('unsupported')
            continue
        ct=volume.sample(cache,grid(p),pins)
        surf,valid,stable=predict(ct,p)
        view=gaussian_filter1d(ct,1.25,axis=0)[Z]
        def xyz(y):
            return b[::2]+4*(y-HALF)[:,None]*v
        np.savez(out/(k+'.npz'),line=b[::2],walk=xyz(walk(view)),brightness=xyz(solve(view,False)),
                 bridge=surf[Z//2],pair=p,valid=valid,stable=stable)
    files={s.name:sha256(s.read_bytes()).hexdigest() for s in out.iterdir()}
    (out/'midlock.json').write_text(json.dumps(files,sort_keys=True))

def score(folder,out,target):
    files={s.name:sha256(s.read_bytes()).hexdigest() for s in out.iterdir() if s.name!='midlock.json'}
    if files!=json.loads((out/'midlock.json').read_text()):
        raise ValueError('half-window predictions changed')
    results=[]
    for k,p in truth(folder):
        d=arc(p)
        mid=at(p,d,[500])[0]
        row={'site':k}
        for m in METHODS:
            row[m+'_ok']=1
        for i,part in enumerate((np.vstack((p[d<500],mid)),np.vstack((mid,p[d>500]))),1):
            if (out/f'{k}{i}.skip').exists():
                for m in METHODS:
                    row[m+'_ok']=0
                continue
            with np.load(out/f'{k}{i}.npz') as data:
                if not np.array_equal(data['pair'],part[[0,-1]]):
                    raise ValueError('half-window endpoint mismatch')
                for m in METHODS:
                    ok=error(part,data[m])[0]<=38 and (m!='bridge' or data['valid'])
                    row[m+'_ok']*=int(ok)
        results.append(row)
    with target.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(results)
    print('both halves',[(m,sum(r[m+'_ok'] for r in results)) for m in METHODS])

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('folder',type=Path)
    cli.add_argument('cache',type=Path)
    cli.add_argument('work',type=Path)
    cli.add_argument('target',type=Path)
    a=cli.parse_args()
    a.work.mkdir()
    job=a.work/'points.json'
    inputs(a.folder,job)
    generate(job,a.cache,a.work/'predictions')
    score(a.folder,a.work/'predictions',a.target)
