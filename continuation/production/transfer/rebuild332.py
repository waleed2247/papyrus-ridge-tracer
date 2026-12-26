"""Reconstruct just the 53 frozen windows, without earlier fits or their CT volumes.

The 43-window selection was done earlier in continuation/joint/effort/fresh.py.
This script recreates those exact sample coordinates using the published manifest.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import tifffile

from prepare332 import GROUPS, PITCH, digest, references

HERE = Path(__file__).resolve().parent
GRAPH_DIGEST = 'eece737012f5e3689c29c23099ac91c42fd7e6cfed0a40b08c0ad4e5117cde97'


def check(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError('changed file '+str(path))
    return raw


def sample(grid, row):
    # Recreate the bilinear interpolation before transposition or column reversal.
    axes = [np.arange(0,n-1,(47.46/PITCH)/20) for n in grid.shape[:2]]
    rr,cc = axes
    a,b = int(row['row']), int(row['col'])
    if int(row['transpose']):
        rr,cc = rr[b:b+80],cc[a:a+40]
    else:
        rr,cc = rr[a:a+40],cc[b:b+80]
    i,j = rr.astype(int)[:,None],cc.astype(int)[None,:]
    u,v = (rr[:,None]-i)[...,None],(cc[None,:]-j)[...,None]
    corners = (grid[i,j], grid[i,j+1], grid[i+1,j], grid[i+1,j+1])
    if not all(np.isfinite(q).all() and (q>0).all() for q in corners):
        raise ValueError('invalid interpolation')
    q = ((1-u)*((1-v)*corners[0]+v*corners[1])+u*((1-v)*corners[2]+v*corners[3])).astype('<f4')
    if int(row['transpose']):
        q = q.swapaxes(0,1)
    if int(row['reverse']):
        q = q[:,::-1]
    if q.shape != (40,80,3) or digest(q) != row['digest']:
        raise ValueError('graph registration changed '+row['case'])
    return np.ascontiguousarray(q)


def rebuild(work, root, offline):
    ext = root/'fibers/coverage/rescue/external'
    sys.path[:0] = [str(root),str(ext)]
    import atlas332
    import graph332
    manifest = check(root/'joint/effort/fresh.csv',GROUPS[2][3])
    rows = list(csv.DictReader(manifest.decode('utf-8').splitlines()))
    pins = json.loads(check(HERE/'graph-pins.json',GRAPH_DIGEST))
    if set(pins) != {row['source']+'/'+k+'.tif' for row in rows for k in 'xyz'}:
        raise ValueError('unexpected set of graph tiles')
    work.mkdir(parents=True,exist_ok=True)
    for folder,_,_,_ in GROUPS:
        if (work/folder).exists():
            raise FileExistsError(work/folder)
    atlas = work/'atlas.parquet'
    if not atlas.is_file() and not offline:
        atlas332.fetch_ranges(atlas)
    graph = work/'graph-cache/graph'
    def get(key):
        path = graph/key
        if offline:
            check(path,pins[key])
        else:
            graph332.get(path,graph332.BASE+graph332.PREFIX+key,pins[key])
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(get,sorted(pins)))
    atlas332.build(atlas,work/'a45',4500,5500)
    atlas332.build(atlas,work/'a55',5500,6500)
    known = np.tile(np.arange(80)<40,(40,1))
    for row in rows:
        src = graph/row['source']
        grid = np.stack([tifffile.imread(src/(k+'.tif')) for k in 'xyz'],-1)
        p = sample(grid,row)
        dest = work/'f'/row['case']
        dest.mkdir(parents=True)
        np.savez(dest/'arrays.npz',P=p,K=known,S=~known,V=np.ones_like(known))
    (work/'f/manifest.csv').write_bytes(manifest)
    count = sum(1 for _ in references(work))
    if count != 53:
        raise ValueError('incomplete inventory')
    print('Verified exactly 10 ATLAS windows and 43 graph windows')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('--continuation',type=Path,default=HERE.parents[1])
    parser.add_argument('--offline',action='store_true')
    args = parser.parse_args()
    rebuild(args.work.resolve(),args.continuation.resolve(),args.offline)
