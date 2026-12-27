"""Oblique CT sections through a seed and two marks. No fibre data."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from hashlib import sha256
import json
from pathlib import Path
import threading
import time

import numpy as np
import requests
from scipy.ndimage import map_coordinates

SOURCE='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/volumes/20260102150214-2.399um-0.2m-78keV-masked.zarr/1/'
PIN='282f60657fa3940a60ad543964edddb30a985052cae324ed8b356e59e9a53fa5'
PITCH=4.798
SHAPE=(38477,13256,13256)
SIDE=128
ZERO=np.array([24.,80.,12.])
EXTENT=np.array([300,160,24])
local=threading.local()

def rows(path,benchmark=True):
    if benchmark and sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Expected the original OneSheet hundred.csv')
    groups={}
    with path.open(encoding='utf-8-sig',newline='') as stream:
        for r in csv.DictReader(stream):
            group=groups.setdefault(r['place'],{})
            name=r['mark']
            if name in group:
                raise ValueError('duplicate mark')
            group[name]=(np.array([float(r[k]) for k in 'zyx'])-.5)/2
    for key,g in groups.items():
        if not key.isdigit() or len(key)>8 or len(g)!=3:
            raise ValueError('Expected numeric place and three rows')
        yield key,np.array([g[k] for k in ('P','AndreasHad04','Abd Elilah')])

def frame(points, length=300):
    if type(length) is not int or length < 300 or length > 900 or length % 2:
        raise ValueError("invalid frame length")
    p,a,b=points
    def unit(u):
        n=np.linalg.norm(u)
        if not np.isfinite(n) or n<1:
            raise ValueError('degenerate view')
        return u/n
    x=unit((a+b)/2-p)
    z=unit(np.cross(x,b-a))
    y=np.cross(z,x)
    basis=np.array([x,y,z])
    view=(points-p)@basis.T+ZERO
    if (view[:,:2]<2).any() or (view[:,:2]>np.array([length,160])-2).any():
        raise ValueError('marks outside review window')
    return p-ZERO@basis,basis,view[:,:2]

def chunks(points, length=300, shape=SHAPE):
    o,b,_=frame(points,length)
    # An 8-voxel lattice with a conservative interpolation halo.
    grid=np.stack(np.meshgrid(*(np.unique(np.r_[np.arange(0,i,8),i]) for i in (length,160,24))),-1)
    q=grid.reshape(-1,3)@b+o
    if (q<0).any() or (q>=np.array(shape)-1).any():
        raise ValueError('section outside scan')
    ids=set()
    for offset in np.ndindex(2,2,2):
        a=(q+8*(2*np.array(offset)-1))//SIDE
        ids.update(map(tuple,np.unique(a.astype(int),axis=0)))
    return sorted(ids)

def name(key):
    return '_'.join(map(str,key))

def fetch(cache,key,source=SOURCE):
    dest=cache/name(key)
    if not dest.exists():
        if not hasattr(local,'s'):
            local.s=requests.Session()
        url=source+name(key).replace('_','/')
        for i in range(6):
            try:
                r=local.s.get(url,timeout=45)
                r.raise_for_status()
                if len(r.content)!=SIDE**3:
                    raise IOError('short chunk')
                tmp=dest.with_suffix('.part')
                tmp.write_bytes(r.content)
                tmp.replace(dest)
                break
            except (requests.RequestException,IOError):
                if i==5:
                    raise
                time.sleep(2**i)
    data=dest.read_bytes()
    if len(data)!=SIDE**3:
        raise IOError(dest)
    return sha256(data).hexdigest()

def sample(points,cache,pins,length=300,shape=SHAPE):
    keys=chunks(points,length,shape)
    lo=np.min(keys,axis=0)*SIDE
    end=(np.max(keys,axis=0)+1)*SIDE
    box=np.full(end-lo,np.nan,dtype=np.float32)
    for key in keys:
        raw=(cache/name(key)).read_bytes()
        if sha256(raw).hexdigest()!=pins[name(key)]:
            raise IOError('changed chunk')
        a=np.array(key)*SIDE-lo
        box[tuple(slice(i,i+SIDE) for i in a)]=np.frombuffer(raw,'u1').reshape((SIDE,)*3)
    o,b,v=frame(points,length)
    z,x,y=np.indices((25,length+1,161),dtype=float)
    grid=np.stack((x,y,z),-1)@b+o-lo
    image=map_coordinates(box,np.moveaxis(grid,-1,0),order=1,cval=np.nan)
    if not np.isfinite(image).all():
        raise ValueError('missing CT')
    return image,v

def stage(source,dest,jobs,custom=False):
    t=time.perf_counter()
    groups=dict(rows(source,not custom))
    tasks=sorted(set(k for pts in groups.values() for k in chunks(pts)))
    print(len(groups),'sections from',len(tasks),'chunks',flush=True)
    r=requests.get(SOURCE+'.zarray',timeout=25)
    r.raise_for_status()
    meta=r.json()
    for k,v in dict(shape=list(SHAPE),dtype='|u1',chunks=[128]*3,order='C',compressor=None,
                    filters=None,dimension_separator='/').items():
        if meta[k]!=v:
            raise ValueError('changed Zarr metadata')
    cache=dest/'chunks'
    cache.mkdir(parents=True,exist_ok=True)
    pins={}
    with ThreadPoolExecutor(jobs) as pool:
        work={pool.submit(fetch,cache,k):name(k) for k in tasks}
        for i,f in enumerate(as_completed(work),1):
            pins[work[f]]=f.result()
            if i%100==0:
                print(i,round(time.perf_counter()-t,1),flush=True)
    (dest/'pins.json').write_text(json.dumps(pins,sort_keys=True)+'\n')
    print('download stage seconds',round(time.perf_counter()-t,2),flush=True)
    for key,pts in groups.items():
        img,v=sample(pts,cache,pins)
        np.savez(dest/(key+'.npz'),ct=img,points=v)
    print('total seconds',round(time.perf_counter()-t,2),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('source',type=Path)
    a.add_argument('dest',type=Path)
    a.add_argument('--jobs',type=int,default=8)
    a.add_argument('--custom',action='store_true')
    stage(**vars(a.parse_args()))
