"""Secondary PHerc0332 graph references. All eligibility checks use only geometry."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
from urllib.request import urlopen

import numpy as np
from scipy.spatial import cKDTree
import tifffile
from predict332 import CELL,digest,save

BASE = 'https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/'
PREFIX = 'graph_patches/v1/band_graph_4000/'
INVENTORY = '836604973d8e02e252e3b9fd8eee938e078e6831b9f80a2758903c1425bb96ba'


def get(file,url,pin):
    if not file.is_file():
        file.parent.mkdir(exist_ok=True,parents=True)
        for retry in range(4):
            try:
                with urlopen(url,timeout=90) as response:
                    data=response.read(32_000_000)
                if digest(data)!=pin:
                    raise OSError('Unexpected source hash')
                file.write_bytes(data)
                break
            except OSError:
                if retry==3:
                    raise
                time.sleep(2**retry)
    if digest(file.read_bytes())!=pin:
        raise ValueError('Source changed '+file.name)
    return file


def candidates(root,start=0,stop=300,z0=5500):
    inv=get(root/'raw_INVENTORY.json',BASE+'INVENTORY.json',INVENTORY)
    pins={e['path'][len(PREFIX):]:e['sha256'] for e in json.loads(inv.read_bytes())['entries']
          if e['path'].startswith(PREFIX)}
    names=sorted({k.split('/')[0] for k in pins if k.endswith('/meta.json')})
    if len(names)!=4000:
        raise ValueError('Unexpected reference inventory')
    def file(key):
        return get(root/'graph'/key,BASE+PREFIX+key,pins[key])
    def eligible(name):
        meta=json.loads(file(name+'/meta.json').read_bytes())
        low,high=meta['bbox']
        return high[2]>=z0 and low[2]<=z0+1000 and meta['area_vx2']>72000
    with ThreadPoolExecutor(8) as pool:
        chosen=[name for name,ok in zip(names[start:stop],pool.map(eligible,names[start:stop])) if ok]
        list(pool.map(file,[name+'/'+a+'.tif' for name in chosen for a in 'xyz']))
    for name in chosen:
        grid=np.stack([tifffile.imread(root/'graph'/name/(a+'.tif')) for a in 'xyz'],-1)
        yield name,grid


def sample(grid,prev,exclude=None,z0=5500):
    valid = (grid>0).all(2)
    r,c = [np.arange(0,n-1,CELL/20) for n in valid.shape]
    i,j = r.astype(int)[:,None], c.astype(int)[None,:]
    u,v = (r[:,None]-i)[...,None], (c[None,:]-j)[...,None]
    xyz = ((1-u)*((1-v)*grid[i,j]+v*grid[i,j+1])+u*((1-v)*grid[i+1,j]+v*grid[i+1,j+1])).astype('<f4')
    ok=valid[i,j]&valid[i+1,j]&valid[i,j+1]&valid[i+1,j+1]&(xyz[...,2]>=z0)&(xyz[...,2]<z0+1000)
    if exclude is not None:
        ok[ok] = ~np.isfinite(exclude.query(xyz[ok],distance_upper_bound=2*CELL)[0])
    for trans in (False,True):
        good=ok.T if trans else ok
        if min(good.shape[0]/40,good.shape[1]/80)<1:
            continue
        z=np.pad((~good).cumsum(0).cumsum(1),((1,0),(1,0)))
        bad=z[40:,80:]+z[:-40,:-80]-z[40:,:-80]-z[:-40,80:]
        count=0
        for a,b in np.argwhere(bad==0):
            p=np.ascontiguousarray((xyz.swapaxes(0,1) if trans else xyz)[a:a+40,b:b+80])
            if any(np.isfinite(tree.query(p.reshape(-1,3),distance_upper_bound=CELL)[0]).any()
                   for tree in prev):
                continue
            prev.append(cKDTree(p.reshape(-1,3)))
            yield p,int(a),int(b),int(trans)
            count+=1
            if count==2:
                return
        if count:
            return


def build(root,out):
    rows,prev=[],[]
    for name,grid in candidates(root):
        for p,a,b,trans in sample(grid,prev):
            if len(rows)>=24:
                break
            case=f'graph_5500_{len(rows):03d}'
            dest=out/case
            dest.mkdir(parents=True)
            k=np.zeros((40,80),bool)
            k[:,:40]=True
            np.savez(dest/'arrays.npz',P=p,K=k,S=~k,V=np.ones_like(k))
            rows.append(dict(case=case,source=name,transpose=trans,row=a,col=b,
                             zmin=float(p[...,2].min()),zmax=float(p[...,2].max()),digest=digest(p.tobytes())))
        if len(rows)>=24:
            break
    save(out/'manifest.csv',rows[:24])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cache',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    if args.out.exists():
        cli.error('Choose a fresh output')
    build(args.cache,args.out)
