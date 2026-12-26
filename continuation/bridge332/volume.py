"""Read local oblique sections of PHerc0332. Public unsigned Zarr v2."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import threading
import time

import numpy as np
import requests
from scipy.ndimage import map_coordinates

URL = ('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
       'PHerc0332/volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr/2/')
SIDE = 128
SHAPE = (8398,3941,3941)
local = threading.local()

def name(k):
    return '_'.join(map(str,k))

def fetch(cache,k):
    dst=cache/name(k)
    if not dst.exists():
        if not hasattr(local,'s'):
            local.s=requests.Session()
        for a in range(5):
            try:
                r=local.s.get(URL+name(k).replace('_','/'),timeout=40)
                if r.status_code==404 and b'<Code>NoSuchKey</Code>' in r.content:
                    # This pinned Zarr declares missing uint8 chunks to be zero.
                    data=bytes(SIDE**3)
                else:
                    r.raise_for_status()
                    data=r.content
                if len(data)!=SIDE**3:
                    raise IOError('short chunk')
                tmp=dst.with_suffix('.part')
                tmp.write_bytes(data)
                tmp.replace(dst)
                break
            except (requests.RequestException,IOError):
                if a==4:
                    raise
                time.sleep(2**a)
    raw=dst.read_bytes()
    if len(raw)!=SIDE**3:
        raise IOError(str(dst))
    return sha256(raw).hexdigest()

def preload(cache,keys,workers=12):
    cache.mkdir(parents=True,exist_ok=True)
    keys=sorted(set(keys))
    with ThreadPoolExecutor(workers) as pool:
        return dict(zip(map(name,keys),pool.map(lambda k:fetch(cache,k),keys)))

def bounds(p):
    # Raw volume coordinates in XYZ, return a chunk box in ZYX.
    q=(p[...,::-1].reshape(-1,3)-1.5)/4
    if not np.isfinite(q).all() or np.any(q<0) or np.any(q>=np.array(SHAPE)-1):
        raise ValueError('outside scan')
    return (np.floor(q.min(0)).astype(int)//SIDE,
            (np.floor(q.max(0)).astype(int)+1)//SIDE)

def keys(p):
    lo,hi=bounds(p)
    return [tuple(i+lo) for i in np.ndindex(tuple(hi-lo+1))]

def sample(cache,p,pins):
    lo,hi=bounds(p)
    block=np.empty((hi-lo+1)*SIDE,dtype='u1')
    for k in keys(p):
        raw=(cache/name(k)).read_bytes()
        if sha256(raw).hexdigest()!=pins[name(k)]:
            raise ValueError('changed scan chunk')
        ix=tuple(slice(j,j+SIDE) for j in (k-lo)*SIDE)
        block[ix]=np.frombuffer(raw,'u1').reshape((SIDE,)*3)
    index=(p[...,::-1]-1.5)/4-lo*SIDE
    return map_coordinates(block,np.moveaxis(index,-1,0),order=1,output='f',cval=np.nan)
