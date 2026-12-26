"""Fetch only the original M7 tiles required for a registered GrowPatch fit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import time
from urllib.request import urlopen
import numpy as np
from snap import profile
from growpatch import CASE,SECOND

BASE=('https://vesuvius-challenge-open-data.s3.amazonaws.com/'
      'PHerc0139/representations/predictions/surfaces/'
      '20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr/0/')


def keys(q):
    store={}
    def locations(x):
        # A superset of corner chunks, including exact integer sites.
        lo=np.floor(x[:,::-1]).astype(np.int32)
        a=lo//192
        for off in np.ndindex(2,2,2):
            b=(lo+off)//192
            if any(off):
                b=b[(b!=a).any(1)]
            for t in np.unique(b[:,0]*10000+b[:,1]*100+b[:,2]):
                store[f'{t//10000}/{(t//100)%100}/{t%100}']=True
        return np.zeros(len(x))
    profile(q,locations)
    return sorted(store)


def fetch(dest,key,pins):
    path=dest/key
    if not path.exists():
        for i in range(5):
            try:
                with urlopen(BASE+key,timeout=60) as response:
                    if response.status!=200:
                        raise OSError('not a complete M7 chunk')
                    raw=response.read(8_000_000)
                if not raw or (pins and hashlib.sha256(raw).hexdigest()!=pins[key]):
                    raise OSError('M7 pin mismatch')
                path.parent.mkdir(exist_ok=True,parents=True)
                with path.open('xb') as f:
                    f.write(raw)
                break
            except OSError:
                if i==4:
                    raise
                time.sleep(2**i)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if pins and digest!=pins[key]:
        raise ValueError('changed M7 data '+key)
    return key,digest


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('gp',type=Path)
    cli.add_argument('level',type=Path)
    cli.add_argument('manifest',type=Path)
    cli.add_argument('--pins',type=Path)
    cli.add_argument('--second',action='store_true')
    a=cli.parse_args()
    name=SECOND if a.second else CASE
    with np.load(a.gp/(name+'.npz'),allow_pickle=False) as raw:
        q=raw['Q'][raw['VQ']].reshape(320,360,3)
    need=['.zarray']+keys(q)
    expected=json.loads(a.pins.read_bytes()) if a.pins else None
    if expected is not None and set(expected)!=set(need):
        raise ValueError('different footprint')
    with ThreadPoolExecutor(6) as pool:
        pins=dict(pool.map(lambda k: fetch(a.level,k,expected),need))
    with a.manifest.open('x') as out:
        out.write(json.dumps(pins,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    main()
