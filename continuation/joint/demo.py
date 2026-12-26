"""Rebuild one PHerc0332 seed and minimal local Zarr, then grow and verify it."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import shutil

import numpy as np
import tifffile

from grow import EXT, CELL, edge, digest, grow, write_mesh
from predict332 import fetch
from graph332 import get, BASE, PREFIX, INVENTORY

HERE = Path(__file__).resolve().parent


def lookup(path, field, name):
    with path.open(newline='') as f:
        row, = [r for r in csv.DictReader(f) if r[field]==name]
    return row


def example(cache, work, name):
    group = {'next_4500':'_lower', 'next_5500':'_next', 'graph_5500':'_graph'}[name[:-4]]
    manifest = name[:-4].replace('_','')+'.csv'
    row = lookup(EXT/manifest, 'case', name)
    expected = lookup(HERE/'predictions.csv','patch',name)
    if expected['joint_refused']!='0' or name in ('graph_5500_022','next_4500_011'):
        raise ValueError('demo requires a non-refused case with default crop')
    work.mkdir()
    inv = get(cache/'raw_INVENTORY.json',BASE+'INVENTORY.json',INVENTORY)
    prefix = PREFIX+row['source']+'/'
    pins = {e['path']:e['sha256'] for e in json.loads(inv.read_bytes())['entries']
            if e['path'].startswith(prefix)}
    grid = []
    for axis in 'xyz':
        key = axis+'.tif'
        path = get(cache/'graph'/row['source']/key,BASE+prefix+key,pins[prefix+key])
        grid.append(tifffile.imread(path))
    xyz = np.stack(grid,-1)
    if int(row['transpose']):
        xyz = xyz.swapaxes(0,1)
    rr,cc = [np.arange(0,n-1,CELL/20)[int(row[k]):int(row[k])+40]
             for k,n in zip(('row','col'),xyz.shape[:2])]
    i,j = rr.astype(int)[:,None], cc.astype(int)[None,:]
    u,v = (rr[:,None]-i)[...,None],(cc[None,:]-j)[...,None]
    b = ((1-u)*((1-v)*xyz[i,j]+v*xyz[i,j+1])+u*((1-v)*xyz[i+1,j]+v*xyz[i+1,j+1])).astype('<f4')
    old = lookup(EXT/('pilot'+group+'.csv'), 'patch',name)
    if digest(b.tobytes()) != old['start_sha256']:
        raise ValueError('starting strip mismatch')
    write_mesh(work/'seed.tifxyz', b)
    pins = json.loads((EXT/('ct'+group+'.json')).read_bytes())
    keys = ['1_.zarray']+['1_'+'_'.join(map(str,p)) for p in edge.cover(*edge.bounds(b.astype(float),1))]
    chunks = cache/'ct'
    chunks.mkdir(exist_ok=True,parents=True)
    def obtain(key):
        fetch(key,chunks,pins)
        target = work/'3'/key[2:].replace('_','/')
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(chunks/key,target)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(obtain,keys))
    got = grow(work/'seed.tifxyz',work/'3',work/'grown.tifxyz')
    if got!=expected['joint']:
        raise ValueError('different geometry, inspect versions and inputs')
    print(name, len(keys)-1, 'chunks, XYZ SHA-256',got)


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('--case',default='next_5500_000')
    a=parser.parse_args()
    example(a.cache,a.work,a.case)
