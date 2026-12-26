"""Predict 47.46 µm growth from a square approved strip and public CT only.

Cache keys use *relative* level 1. For 332 this is scan L3, in L2 coordinates.
For 139 it is scan L1, in L0 coordinates. Never share cache roots across scans.
"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.request import urlopen
import xml.etree.ElementTree as ET

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]),str(HERE.parents[2])]
import edge
from edge_grid import bounds, cover, frame
from transport import solve

BASE='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
SCANS={
    '139':(9.362,(10487,3311,3311),
           '12f2a8ad1b1b2f685df8f8211fb5413df235a70e13d8c3161040c85ee12445ca',
           'PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/1/'),
    '332':(9.596,(4199,1971,1971),
           '35e8e90e7641194c9c74e5c5113800a3c7945718e275319fc07a8a99b3238f00',
           'PHerc0332/volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr/3/'),
}
HEADER='1_.zarray'


def band(seed):
    q=np.asarray(seed)
    if (q.ndim!=3 or q.dtype!=np.dtype('<f4') or q.shape[2]!=3 or
            q.shape[0]!=q.shape[1] or len(q)<11 or not np.isfinite(q).all() or (q<=0).any()):
        raise ValueError('expected a square float32 checked strip in positive XYZ')
    b=q.astype(float)
    axes=np.stack(frame(b))
    if not np.allclose(axes@axes.T,np.eye(3),atol=1e-6):
        raise ValueError('collapsed tangent frame')
    return b


@lru_cache(maxsize=4)
def tracker(pitch):
    # The original wide tracker uses a module constant. Load a private copy
    # per pitch so parallel calls cannot change another scan's step size.
    spec=importlib.util.spec_from_file_location('_local_edge',edge.__file__)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.CELL=47.46/pitch
    return mod


def forecast(seed,ct,lo,factor,pitch_um):
    b=band(seed)
    ct,lo=np.asarray(ct),np.asarray(lo)
    if (ct.ndim!=3 or ct.dtype!=np.uint8 or min(ct.shape)<12 or lo.shape!=(3,) or
            not np.isfinite(lo).all() or factor not in (2,4) or not np.isfinite(pitch_um)
            or pitch_um<=0):
        raise ValueError('expected a uint8 ZYX crop, ZYX origin, factor 2 or 4 and positive pitch')
    e=tracker(float(pitch_um))
    f,_,n=frame(b)
    fields=e.tensors(ct,f,n)
    paths,valid=e.march(b,len(b),fields,lo,factor,f,n)
    del fields
    def grid(q,ok):
        if not np.isfinite(q[ok]).all() or (q[ok]<=0).any():
            raise ValueError('invalid forecast coordinate')
        return np.concatenate([seed,np.where(ok[...,None],q,-1.)],axis=1).astype('<f4')
    return grid(paths[3],valid[3]),grid(*solve(b,ct,lo,factor,cell=e.CELL))


def required(seed,scan):
    if scan not in SCANS:
        raise ValueError('unknown scan')
    lo,hi=bounds(band(seed),1)
    if (lo<0).any() or (hi>=SCANS[scan][1]).any():
        raise ValueError('crop runs outside the scan')
    return [HEADER]+sorted('1_'+'_'.join(map(str,t)) for t in cover(lo,hi))


def fetch(scan,key):
    path=SCANS[scan][3]+key[2:].replace('_','/')
    for attempt in range(4):
        try:
            with urlopen(BASE+path,timeout=60) as r:
                if r.status!=200:
                    raise OSError('incomplete S3 response')
                return r.read(128**3+1)
        except HTTPError as err:
            if err.code==404 and key!=HEADER:
                xml=ET.fromstring(err.read(8192))
                if xml.findtext('Code')=='NoSuchKey' and xml.findtext('Key')==path:
                    # These exact Zarr v2 stores declare fill_value=0.
                    return bytes(128**3)
                raise
            if err.code<500 or attempt==3:
                raise
        except OSError:
            if attempt==3:
                raise
        time.sleep(2**attempt)


def stage(seed,cache,pins,scan,download=False):
    """Check a footprint. Without pins the returned checksums record first use.

    Provide a complete dict or JSON path for independent chunk verification.
    A missing file may be fetched only with explicit download=True.
    """
    keys=required(seed,scan)
    if isinstance(pins,(str,Path)):
        pins=json.loads(Path(pins).read_bytes())
    if pins is not None and (not isinstance(pins,dict) or any(k not in pins for k in keys[1:])):
        raise ValueError('missing CT digest')
    cache=Path(cache)
    if download:
        cache.mkdir(exist_ok=True,parents=True)

    def verify(key):
        path=cache/key
        missing=not path.exists()
        if missing and download and not path.is_symlink():
            raw=fetch(scan,key)
        else:
            raw=path.read_bytes()
        h=sha256(raw).hexdigest()
        if key==HEADER:
            if h!=SCANS[scan][2]:
                raise ValueError('wrong CT scan, level or array metadata')
        elif len(raw)!=128**3:
            raise ValueError('wrong CT size '+key)
        if pins is not None and pins.get(key,h)!=h:
            raise ValueError('changed CT bytes '+key)
        if missing:
            with path.open('xb') as f:
                f.write(raw)
        return h

    checked={HEADER:verify(HEADER)}
    with ThreadPoolExecutor(4) as pool:
        checked.update(zip(keys[1:],pool.map(verify,keys[1:]),strict=True))
    return checked


def from_cache(seed,cache,pins,scan):
    hashes=stage(seed,cache,pins,scan)
    ct,lo,factor=edge.volume(Path(cache),band(seed),hashes,level=1)
    return forecast(seed,ct,lo,factor,SCANS[scan][0])
