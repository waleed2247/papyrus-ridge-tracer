"""Fetch only raw CT around blind PHerc0139 contacts. No labels or fitted surfaces."""
import argparse
import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile
import threading
import time
import xml.etree.ElementTree as ET

import numpy as np

BASE = ('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
        'PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/')
PITCH_UM = 9.362
GRID = np.array([20974,6621,6621])
BLOCK = 128
META = {
    '.zattrs':'97e968dbbf11cc856dc57648aaaa9e6cade5e6575472dcfdeac7cfa50f546dd9',
    '0_.zarray':'562679cffc09a94b7342a38c37e49f433a4dfa6e3c93b7599dbeaec791186a35',
    '1_.zarray':'12f2a8ad1b1b2f685df8f8211fb5413df235a70e13d8c3161040c85ee12445ca',
}
_LOCAL = threading.local()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def starts(source):
    with Path(source).open('r',encoding='utf-8-sig',newline='') as f:
        r = csv.DictReader(f)
        if r.fieldnames!=['nr','x','y','z']:
            raise ValueError('Expected nr,x,y,z')
        data = np.array([[int(row[k]) for k in r.fieldnames] for row in r],np.int64)
    if len(data)!=12 or not np.array_equal(data[:,0],np.arange(1,13)):
        raise ValueError('Missing, duplicate or unordered cases')
    xyz = data[:,1:]
    if len(np.unique(xyz,axis=0))!=len(xyz) or np.any((xyz<0)|(xyz>=GRID[::-1])):
        raise ValueError('Invalid contact coordinates')
    return xyz


def box(xyz,level=1,radius_um=3000):
    if level not in (0,1) or radius_um<=0:
        raise ValueError('Expected CT level 0 or 1 and a positive radius')
    f = 2**level
    center = (np.asarray(xyz,dtype=float)[::-1]-(f-1)/2)/f
    r = radius_um/(PITCH_UM*f)
    lo,hi = np.floor(center-r).astype(int),np.ceil(center+r).astype(int)
    if np.any(lo<0) or np.any(hi>=(GRID+f-1)//f):
        raise ValueError('CT box outside volume')
    return lo,hi


def blocks(lo,hi,level):
    for p in itertools.product(*(range(x//BLOCK,y//BLOCK+1) for x,y in zip(lo,hi))):
        yield '_'.join(map(str,(level,*p))),np.array(p)*BLOCK


def load(cache,xyz,level=1,radius_um=3000,pins=None):
    """Return CT in ZYX order, inclusive ZYX lower grid index, and level scale."""
    lo,hi = box(xyz,level,radius_um)
    out = np.empty(tuple(hi-lo+1),np.uint8)
    for key,origin in blocks(lo,hi,level):
        data = (Path(cache)/key).read_bytes()
        if len(data)!=BLOCK**3 or (pins is not None and digest(data)!=pins[key]):
            raise ValueError('Unexpected CT for '+key)
        a,b = np.maximum(lo,origin),np.minimum(hi+1,origin+BLOCK)
        block = np.frombuffer(data,dtype='u1').reshape((BLOCK,)*3)
        out[tuple(map(slice,a-lo,b-lo))] = block[tuple(map(slice,a-origin,b-origin))]
    return out,lo,2**level


def read_remote(key):
    import requests
    if not hasattr(_LOCAL,'session'):
        _LOCAL.session = requests.Session()
    url = BASE+key.replace('_','/')
    with _LOCAL.session.get(url,timeout=(12,50)) as r:
        if r.status_code==404 and key not in META:
            err = ET.fromstring(r.content[:8192])
            if err.findtext('Code')=='NoSuchKey' and err.findtext('Key')==url.split('/',3)[3]:
                return bytes(BLOCK**3)
        r.raise_for_status()
        if r.status_code!=200 or (key not in META and len(r.content)!=BLOCK**3):
            raise OSError('Unexpected CT response for '+key)
        return r.content


def retrieve(cache,key,expected,offline):
    dest = cache/key
    if dest.is_file() or offline:
        data = dest.read_bytes()
    else:
        for trial in range(4):
            try:
                data = read_remote(key)
                break
            except OSError:
                if trial==3:
                    raise
                time.sleep(2**trial)
        if expected is not None and digest(data)!=expected:
            raise ValueError('Unexpected CT hash for '+key)
        with NamedTemporaryFile(dir=cache,delete=False) as t:
            t.write(data)
        Path(t.name).replace(dest)
    h = digest(data)
    if (expected is not None and expected!=h) or (key not in META and len(data)!=BLOCK**3):
        raise ValueError('Unexpected cached bytes for '+key)
    return h


def plan(points,level,radius):
    keys = {}
    for nr,xyz in enumerate(points,1):
        lo,hi = box(xyz,level,radius)
        center = (lo+hi)/2
        for key,origin in blocks(lo,hi,level):
            priority = float(np.linalg.norm(origin+(BLOCK-1)/2-center))
            keys[key]=min((priority,nr),keys.get(key,(math.inf,0)))
    return sorted(keys,key=keys.get)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('starts',type=Path)
    cli.add_argument('cache',type=Path)
    cli.add_argument('--level',type=int,choices=(0,1),default=1)
    cli.add_argument('--radius-um',type=int,default=3000)
    cli.add_argument('--jobs',type=int,default=8)
    cli.add_argument('--offline',action='store_true')
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument('--pins',type=Path)
    group.add_argument('--record',type=Path)
    a = cli.parse_args()
    inputs = starts(a.starts)
    keys = plan(inputs,a.level,a.radius_um)
    expected = json.loads(a.pins.read_bytes()) if a.pins else {}
    if a.pins and set(expected)!=set(keys)|set(META):
        raise ValueError('Changed CT plan')
    if a.offline and not a.pins:
        cli.error('Provide pins for offline verification')
    a.cache.mkdir(exist_ok=True,parents=True)
    pins = {k:retrieve(a.cache,k,v,a.offline) for k,v in META.items()}
    if a.pins and not pins.items()<=expected.items():
        raise ValueError('Metadata mismatch')
    print(len(keys),'chunks,',len(keys)*BLOCK**3,'bytes',flush=True)
    def one(key):
        return key,retrieve(a.cache,key,expected.get(key),a.offline)
    with ThreadPoolExecutor(a.jobs) as pool:
        for index,(key,sha) in enumerate(pool.map(one,keys),1):
            pins[key] = sha
            if index%24==0:
                print(index,'complete',flush=True)
    if a.record:
        with a.record.open('x') as out:
            json.dump(pins,out,indent=2,sort_keys=True)
            out.write('\n')
    print('Verified',len(keys),'CT chunks',flush=True)


if __name__=='__main__':
    main()
