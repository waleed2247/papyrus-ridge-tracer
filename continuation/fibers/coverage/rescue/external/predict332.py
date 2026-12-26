"""Run the original CT pilot on approved 40x40 strips. No withheld coordinates in solve()."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.request import urlopen
import xml.etree.ElementTree as ET

import numpy as np
import tifffile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]))
import edge

BASE = ('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
        'PHerc0332/volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr/3/')
PITCH = 9.596
CELL = 47.46/PITCH


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, rows):
    with path.open('x',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def fetch(key,cache,expected):
    file = cache/key
    sub = key[2:].replace('_','/')
    if not file.exists():
        for attempt in range(4):
            try:
                try:
                    with urlopen(BASE+sub,timeout=70) as r:
                        data=r.read(128**3+1)
                except HTTPError as e:
                    if e.code!=404:
                        raise
                    xml = ET.fromstring(e.read(8192))
                    if (xml.findtext('Code')!='NoSuchKey' or
                            xml.findtext('Key')!=(BASE+sub).split('/',3)[3]):
                        raise
                    data = bytes(128**3)
                if sub!='.zarray' and len(data)!=128**3:
                    raise OSError('Unexpected size')
                break
            except OSError:
                if attempt==3:
                    raise
                time.sleep(2**attempt)
        file.write_bytes(data)
    pin = digest(file.read_bytes())
    if expected is not None and pin!=expected[key]:
        raise ValueError('CT hash mismatch '+key)
    return pin


def prepare(cases,cache,out,pins,expand):
    cache.mkdir(parents=True,exist_ok=True)
    out.mkdir()
    seeds = {}
    original = edge.bounds
    def wider(band,level):
        lo,hi=original(band,level)
        return lo-32,hi+32
    keys = {'1_.zarray'}
    for p in sorted(cases.glob('*/arrays.npz')):
        band,k,s = edge.approved(p.parent)
        if band.shape!=(40,40,3) or not k[:,:40].all() or k.shape!=(40,80):
            raise ValueError('Unexpected geometry')
        seeds[p.parent.name] = band
        box = wider if p.parent.name in expand else original
        keys.update('1_'+'_'.join(map(str,pos)) for pos in edge.cover(*box(band,1)))
    if not seeds:
        raise ValueError('No patches')
    keys = sorted(keys)
    expected = None if pins is None else json.loads(pins.read_text())
    if expected is not None and set(expected)!=set(keys):
        raise ValueError('Different CT plan')
    print(len(seeds),'cases and',len(keys)-1,'chunks',flush=True)
    with ThreadPoolExecutor(10) as pool:
        hashes = dict(zip(keys,pool.map(lambda k: fetch(k,cache,expected),keys)))
    meta=json.loads((cache/'1_.zarray').read_bytes())
    if (meta['shape']!=[4199,1971,1971] or meta['chunks']!=[128]*3 or meta['order']!='C'
            or meta['dtype']!='|u1' or meta['compressor'] is not None or meta['fill_value']!=0):
        raise ValueError('Unexpected level 3 format')
    (out/'chunks.json').write_text(json.dumps(hashes,indent=2)+'\n')
    edge.CELL = CELL
    rows=[]
    for name,band in seeds.items():
        try:
            edge.bounds=wider if name in expand else original
            ct,lo,factor=edge.volume(cache,band,hashes)
        finally:
            edge.bounds=original
        surface,valid,chosen,err=edge.solve(band,ct,lo,factor)
        q=np.concatenate((band,surface),axis=1).astype('<f4')
        v=np.concatenate((np.ones_like(valid),valid),axis=1)
        q[~v]=-1
        np.savez_compressed(out/(name+'.npz'),Q=q,VQ=v)
        sampled=q[::4,::4]
        dest=out/'patches'/name
        dest.mkdir(parents=True)
        for i,axis in enumerate('xyz'):
            tifffile.imwrite(dest/(axis+'.tif'),sampled[...,i])
        (dest/'meta.json').write_text(json.dumps(dict(format='tifxyz',volume='20251211183505',
                                                      scale=[1/(4*CELL)]*2)))
        rows.append(dict(patch=name,mode=edge.MODES[chosen],valid=int(valid.sum()),
                         start_sha256=digest(q[:,:40].tobytes()),sampled_sha256=digest(sampled.tobytes()),
                         prediction_sha256=digest(q.tobytes()+v.tobytes())))
        print('Predicted',name,flush=True)
    save(out/'predictions.csv',rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('cases','cache','out'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--pins',type=Path)
    cli.add_argument('--expand',action='append',default=[],help='Widen CT crop by 32 level-3 voxels for a named pilot outside the original crop')
    a=cli.parse_args()
    prepare(a.cases,a.cache,a.out,a.pins,a.expand)
