"""Stage exact local M7 and normal-grid support for 88 approved PHerc. 332 strips.

The M7 bounds use only checked seed positions. No GrowPatch run or scores.
Stored chunks are unmodified. The local OME metadata exposes level 0 only.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'transfer'))
import m7_332 as m7
import grids332 as grids
from edge import approved

MANIFESTS = {
    'g':(24,'6258d8184225d92d19d33a5df705cb89671691988ad469042d1027b55931951f'),
    'n':(32,'9411625084c1125d03070baabbd6388d15f4593a6af68d43c2630bff7751e7fa'),
    'l':(32,'54ad3b99c1794788288d9436eedd0645d9ac74a0af2c3c043c34c9e380d172f0'),
}
SEEDS='0dd40511ece7f0afdf48519a2153361d9938d545592bb4987a609c41cac073a3'
RANGES=[('yz',500,3670),('xz',795,2770),('xy',4150,6820)]
NORMAL_SHA='48993ec37e5b808b3e152abaf6c6aaa5b955be59a4467d33fc442606f80886c2'
PIN_SHA='b67fd4b9d7b6599c6d1b9baf0a66898f066f3b5649de055024fa441acc590216'
# These two public chunks decode to background. Preserve them exactly in the
# bounded store. validate_support must still reject either for active corrections.
BACKGROUND={'28/9/3','33/6/16'}


def footprint(work):
    need=set()
    seed_hash=sha256()
    for group,(count,pin) in MANIFESTS.items():
        manifest=work/group/'manifest.csv'
        if m7.digest(manifest.read_bytes())!=pin:
            raise ValueError('changed case list '+group)
        rows=list(csv.DictReader(manifest.read_text().splitlines()))
        if len(rows)!=count:
            raise ValueError('incomplete cohort')
        for row in rows:
            key=row['case']
            b,known,target=approved(work/group/key)
            if b.shape!=(40,40,3) or known.shape!=(40,80) or not target[:,40:].all():
                raise ValueError('invalid seed '+key)
            seed_hash.update(key.encode()+b.astype('<f4').tobytes())
            end=b[:,-1]+(40./7)*(b[:,-1]-b[:,-8])
            xyz=np.vstack((b.reshape(-1,3),end))
            lo=np.floor(xyz.min(0)[::-1]/192).astype(int)-1
            hi=np.floor(xyz.max(0)[::-1]/192).astype(int)+1
            if (lo<0).any() or (hi*192>=m7.SHAPE).any():
                raise ValueError('outside scan')
            need.update('/'.join(map(str,k)) for k in product(
                *[range(x,y+1) for x,y in zip(lo,hi)]))
    if seed_hash.hexdigest()!=SEEDS or len(need)!=1286:
        raise ValueError('changed approval inventory')
    return need


def keep(path,raw):
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    elif path.read_bytes()!=raw:
        raise ValueError('conflicting cached object '+str(path))


def stage_m7(work,dest,jobs,offline):
    need=footprint(work)
    blob=(HERE/'m7-88.json').read_bytes()
    if m7.digest(blob.replace(b'\r\n',b'\n'))!=PIN_SHA:
        raise ValueError('changed M7 pin file')
    pins=json.loads(blob)
    if set(pins)!=need:
        raise ValueError('unexpected M7 manifest')
    for key,expected in m7.META.items():
        path=dest/key
        src=dest/'.zattrs.source' if key=='.zattrs' else path
        raw=src.read_bytes() if src.is_file() or offline else m7.download(key,expected)
        if m7.digest(raw)!=expected:
            raise ValueError('changed metadata '+key)
        if not offline:
            keep(src,raw)
        if key=='.zattrs':
            attrs=json.loads(raw)
            scale=attrs['multiscales'][0]
            scale['datasets']=scale['datasets'][:1]
            raw=json.dumps(attrs,sort_keys=True).encode()
            if not offline:
                keep(path,raw)
            if path.read_bytes()!=raw:
                raise ValueError('changed local metadata')
    flag=dest/'.origin-absent'
    if not offline and not flag.exists():
        if m7.download('0/0/0/0',None) is not None:
            raise ValueError('unexpected origin tile')
        keep(flag,b'NoSuchKey\n')
    if (dest/'0/0/0/0').exists() or flag.read_bytes()!=b'NoSuchKey\n':
        raise ValueError('changed origin status')

    def check(key):
        path=dest/'0'/key
        raw=(path.read_bytes() if path.is_file() or offline else m7.download('0/'+key,pins[key]))
        if m7.digest(raw)!=pins[key] or m7.nonempty(raw)!=(key not in BACKGROUND):
            raise ValueError('missing or altered M7 tile '+key)
        if not path.exists():
            keep(path,raw)
        return len(raw)
    with ThreadPoolExecutor(jobs) as pool:
        total=sum(pool.map(check,sorted(need)))
    print('Verified',len(need),'M7 chunks and',total,'compressed bytes.',flush=True)


def stage_grids(root,jobs,offline):
    keys=[f'{axis}/{i:06}.grid' for axis,lo,hi in RANGES for i in range(lo,hi)]
    def check(key):
        path=root/key
        if not path.exists() and not offline:
            for i in range(5):
                try:
                    with urlopen(grids.BASE+key,timeout=60) as r:
                        raw=r.read(8_000_000)
                        if r.status!=200 or len(raw)==8_000_000:
                            raise OSError('expected full grid file')
                    break
                except OSError:
                    if i==4:
                        raise
                    time.sleep(2**i)
            if key!='metadata.json' and raw and raw[:4]!=b'VCGS':
                raise ValueError('unexpected normal grid '+key)
            keep(path,raw)
        raw=path.read_bytes()
        return m7.digest(raw),len(raw)
    if check('metadata.json')[0]!=grids.META:
        raise ValueError('normal grid metadata changed')
    h=sha256()
    total=0
    with ThreadPoolExecutor(jobs) as pool:
        for key,(digest,size) in zip(keys,pool.map(check,keys),strict=True):
            h.update((key+' '+digest+'\n').encode())
            total+=size
    if len(keys)!=7815 or h.hexdigest()!=NORMAL_SHA:
        raise ValueError('normal grid inventory mismatch')
    print('Verified',len(keys),'normal grids and',total,'bytes.',flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('work','m7','grids'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--jobs',type=int,default=6)
    args=parser.parse_args()
    stage_m7(args.work,args.m7,args.jobs,args.offline)
    stage_grids(args.grids,args.jobs,args.offline)
