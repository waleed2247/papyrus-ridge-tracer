"""Read only intersected XY tiles and needed Z ranges. Never assume missing means zero."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor,as_completed
from hashlib import sha256
import json
from pathlib import Path
import time
import threading
import numpy as np
import requests
from scipy.ndimage import map_coordinates
from catalog import fixtures,SCALE

ROOT='https://vesuvius-challenge-open-data.s3.amazonaws.com/'
URL={'1451':ROOT+'PHerc1451/volumes/20260319101107-2.399um-0.2m-78keV-masked.zarr/2/',
     '0139':ROOT+'PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/0/'}
SHAPES={'1451':[14986,5203,5203],'0139':[20974,6621,6621]}
SPAN=384
HALF=128
DEPTH=8


def axes(b):
    a=b*np.pi/12
    u=np.array([np.cos(a),np.sin(a)])
    return np.stack([u,[-u[1],u[0]]])


def grid(s,p,b):
    scale=SCALE[s]
    x,y,z=(p-(scale-1)/2)/scale
    a,t=np.mgrid[0:SPAN+1,-HALF:HALF+1]
    xy=np.stack([a,t],-1)@axes(b)+[x,y]
    zs=z+np.arange(-DEPTH,DEPTH+1)
    return xy,zs


def plan(s,p,b):
    xy,zs=grid(s,p,b)
    start=int(np.floor(zs[0]))
    stop=int(np.floor(zs[-1]))+2
    tiles=set()
    corner=np.floor(xy).astype(int)
    for offset in ((0,0),(0,1),(1,0),(1,1)):
        chunks=(corner+offset)//128
        tiles.update(np.unique(chunks[...,1]*1000+chunks[...,0]).tolist())
    for code in sorted(tiles):
        y,x=divmod(code,1000)
        for z in range(start//128,(stop-1)//128+1):
            yield s,z,y,x,max(0,start-z*128),min(128,stop-z*128)


def name(task):
    return '_'.join(map(str,task))


thread=threading.local()


def fetch(task,folder):
    s,z,y,x,lo,hi=task
    path=folder/name(task)
    a,b=lo*16384,hi*16384
    if not path.exists():
        if not hasattr(thread,'session'):
            thread.session=requests.Session()
        url=URL[s]+f'{z}/{y}/{x}'
        for attempt in range(4):
            try:
                r=thread.session.get(url,headers={'Range':f'bytes={a}-{b-1}'},timeout=24)
                if r.status_code==206 and r.headers.get('Content-Range')==f'bytes {a}-{b-1}/2097152':
                    data=r.content
                elif r.status_code==404 and b'<Code>NoSuchKey</Code>' in r.content:
                    # Both pinned Zarr headers declare sparse uint8 fill zero.
                    data=bytes(b-a)
                elif r.status_code==200 and len(r.content)==128**3:
                    data=r.content[a:b]
                else:
                    raise IOError((r.status_code,r.headers.get('Content-Range')))
                if len(data)!=b-a:
                    raise IOError('short read')
                path.write_bytes(data)
                break
            except (IOError,requests.RequestException) as exc:
                if attempt==3:
                    raise
                time.sleep(2**attempt)
    raw=path.read_bytes()
    if len(raw)!=b-a:
        raise ValueError(name(task))
    return sha256(raw).hexdigest()


def slab(folder,pins,s,p,b):
    xy,zs=grid(s,p,b)
    origin=np.floor(xy.min((0,1))).astype(int)
    end=np.floor(xy.max((0,1))).astype(int)+2
    start=int(np.floor(zs[0]))
    stop=int(np.floor(zs[-1]))+2
    a=np.full((stop-start,*(end-origin)[::-1]),np.nan,dtype=np.float32)
    for task in plan(s,p,b):
        raw=(folder/name(task)).read_bytes()
        if sha256(raw).hexdigest()!=pins[name(task)]:
            raise ValueError('cache mismatch')
        _,z,y,x,lo,hi=task
        anchor=np.array([x,y])*128
        left=np.maximum(origin,anchor)
        right=np.minimum(end,anchor+128)
        def box(pt):
            return tuple(map(slice,(left-pt)[::-1],(right-pt)[::-1]))
        dst=slice(z*128+lo-start,z*128+hi-start)
        a[(dst,)+box(origin)]=np.frombuffer(raw,np.uint8).reshape(-1,128,128)[(slice(None),)+box(anchor)]
    x,y=(xy-origin).transpose(2,0,1)
    out=map_coordinates(a,np.broadcast_arrays((zs-start)[:,None,None],y,x),order=1,cval=np.nan)
    if not np.isfinite(out).all():
        raise ValueError('missing CT')
    return out


def stage(data,folder,jobs):
    folder.mkdir(exist_ok=True)
    for s in URL:
        raw=requests.get(URL[s]+'.zarray',timeout=30)
        raw.raise_for_status()
        h=raw.json()
        if not(h['shape']==SHAPES[s] and h['chunks']==[128]*3 and h['compressor'] is None and
               h['fill_value']==0 and h['dtype']=='|u1' and h['order']=='C' and h['dimension_separator']=='/' and not h['filters']):
            raise ValueError('incompatible Zarr')
    tasks=sorted({k for s,i,p,b in fixtures(data) for k in plan(s,p,b)},reverse=True)
    print(len(tasks),'byte ranges',flush=True)
    hashes={}
    with ThreadPoolExecutor(jobs) as pool:
        fut={pool.submit(fetch,k,folder):k for k in tasks}
        for j,f in enumerate(as_completed(fut),1):
            key=name(fut[f])
            try:
                hashes[key]=f.result()
            except Exception as e:
                print('missing',key,str(e)[:160],flush=True)
            if j%50==0:
                print(j,len(hashes),flush=True)
    if len(hashes)!=len(tasks):
        raise ValueError('incomplete cache')
    (folder/'pins.json').write_text(json.dumps(hashes,sort_keys=True,indent=1)+'\n')


if __name__=='__main__':
    cli=ArgumentParser()
    cli.add_argument('data',type=Path)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--jobs',type=int,default=6)
    stage(**vars(cli.parse_args()))
