"""Public PHerc. 1451 M7 neighbourhoods for the original 20 starts only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from hashlib import sha256
import time
import json
import argparse

import numcodecs
import numpy as np
import requests
from scipy.ndimage import map_coordinates
from slabs import grid
from catalog import catalog,start


BASE=('https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc1451/'
      'representations/predictions/surfaces/'
      '20260319101107-surface-20260413222639-surface-m7-L2-th0.2.zarr/0/')


def bounds(p,b):
    xy,z=grid('1451',p,b)
    lo=np.floor([z.min(),*xy.min((0,1))[::-1]]).astype(int)
    hi=np.floor([z.max(),*xy.max((0,1))[::-1]]).astype(int)+2
    keys=list(product(*(range(a,c+1) for a,c in zip(lo//192,(hi-1)//192))))
    return xy,z,lo,hi,keys


def name(k):
    return '_'.join(map(str,k))


def stage(file,folder,jobs):
    folder.mkdir(exist_ok=True)
    meta=requests.get(BASE+'.zarray',timeout=30).json()
    if (meta['chunks']!=[192]*3 or meta['shape']!=[14986,5203,5203] or meta['dtype']!='|u1'
            or meta['compressor']['id']!='blosc' or meta['order']!='C' or meta['fill_value']!=0):
        raise ValueError('wrong volume')
    g=catalog(file,'1451')
    keys=sorted({k for i in range(1,21) for k in bounds(*start(g[i]))[-1]})
    def fetch(k):
        f=folder/name(k)
        if not f.exists():
            for j in range(4):
                try:
                    r=requests.get(BASE+'/'.join(map(str,k)),timeout=25)
                    if r.status_code==404 and b'<Code>NoSuchKey</Code>' in r.content:
                        data=b''
                    else:
                        r.raise_for_status()
                        data=r.content
                        if len(numcodecs.Blosc().decode(data))!=192**3:
                            raise ValueError('incomplete')
                    f.write_bytes(data)
                    break
                except Exception:
                    if j==3:
                        raise
                    time.sleep(2**j)
        return name(k),sha256(f.read_bytes()).hexdigest()
    with ThreadPoolExecutor(jobs) as pool:
        pins=dict(pool.map(fetch,keys))
    (folder/'support.json').write_text(json.dumps(pins,sort_keys=True,indent=1)+'\n')


def load(folder,pins,p,b):
    xy,z,lo,hi,keys=bounds(p,b)
    vol=np.zeros(tuple(hi-lo),np.uint8)
    for key in keys:
        raw=(folder/name(key)).read_bytes()
        if sha256(raw).hexdigest()!=pins[name(key)]:
            raise ValueError('different M7 bytes')
        if raw:
            block=np.frombuffer(numcodecs.Blosc().decode(raw),'u1').reshape((192,)*3)
            pos=np.array(key)*192
            a,c=np.maximum(pos,lo),np.minimum(pos+192,hi)
            def box(pt):
                return tuple(map(slice,a-pt,c-pt))
            vol[box(lo)]=block[box(pos)]
    x,y=xy.transpose(2,0,1)
    return map_coordinates(vol,np.broadcast_arrays(z[:,None,None]-lo[0],y-lo[1],x-lo[2]),
                           order=1,output=np.float32)/255


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('file',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--jobs',type=int,default=6)
    stage(**vars(ap.parse_args()))
