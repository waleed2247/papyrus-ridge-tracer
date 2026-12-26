"""Select disjoint PHerc. 332 windows using geometry and the prior CT inventory only."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import sys

import numpy as np
from scipy.spatial import cKDTree
import tifffile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXT = ROOT / 'fibers/coverage/rescue/external'
sys.path[:0] = [str(ROOT), str(EXT)]
from edge_grid import bounds, cover
from predict332 import CELL, digest, save
from graph332 import PREFIX, INVENTORY


PREVIOUS = [('a45','atlas4500','4500'), ('a55','atlas5500','5500'),
            ('g','graph5500','_graph'), ('n','next5500','_next'), ('l','next4500','_lower')]


def prior_pins():
    pins = {}
    for _, _, tag in PREVIOUS:
        for k,v in json.loads((EXT/('ct'+tag+'.json')).read_bytes()).items():
            if pins.setdefault(k,v)!=v:
                raise ValueError('different pins for the same CT chunk')
    if len(pins)!=358 or '1_.zarray' not in pins:
        raise ValueError('expected metadata and 357 CT chunks')
    return pins


def prior_geometry(work):
    points, used = [], set()
    for folder, manifest, _ in PREVIOUS:
        with (EXT/(manifest+'.csv')).open() as file:
            for r in csv.DictReader(file):
                used.add(r['source'])
                with np.load(work/folder/r['case']/'arrays.npz',allow_pickle=False) as src:
                    p = src['P'].astype('<f4')
                if p.shape!=(40,80,3) or digest(p.tobytes())!=r['digest']:
                    raise ValueError('prior geometry changed')
                points.append(p.reshape(-1,3))
    if len(points)!=98 or len(used)!=90:
        raise ValueError('unexpected prior exclusions')
    return points, used


def sources(cache, used):
    # No downloads, no filtering by which files happen to be present.
    raw = (cache/'raw_INVENTORY.json').read_bytes()
    if digest(raw)!=INVENTORY:
        raise ValueError('unexpected graph inventory')
    pins = {e['path'][len(PREFIX):]:e['sha256'] for e in json.loads(raw)['entries']
            if e['path'].startswith(PREFIX)}
    names = sorted({k.split('/')[0] for k in pins if k.endswith('/meta.json')})
    if len(names)!=4000:
        raise ValueError('unexpected graph source count')

    def checked(key):
        path = cache/'graph'/key
        if digest(path.read_bytes())!=pins[key]:
            raise ValueError('graph source changed '+key)
        return path

    for rank, name in enumerate(names[:900]):
        if name in used:
            continue
        meta = json.loads(checked(name+'/meta.json').read_bytes())
        low,high = meta['bbox']
        if high[2]<4500 or low[2]>6500 or meta['area_vx2']<=72000:
            continue
        xyz = np.stack([tifffile.imread(checked(name+'/'+k+'.tif')) for k in 'xyz'],-1)
        yield rank, name, xyz


def sample(grid, tree, pins):
    valid = (grid>0).all(2)
    r,c = [np.arange(0,n-1,CELL/20) for n in valid.shape]
    i,j = r.astype(int)[:,None], c.astype(int)[None,:]
    u,v = (r[:,None]-i)[...,None], (c[None,:]-j)[...,None]
    xyz = ((1-u)*((1-v)*grid[i,j]+v*grid[i,j+1])+u*((1-v)*grid[i+1,j]+v*grid[i+1,j+1])).astype('<f4')
    ok = valid[i,j]&valid[i+1,j]&valid[i,j+1]&valid[i+1,j+1]&(xyz[...,2]>=4500)&(xyz[...,2]<6500)
    ok[ok] = ~np.isfinite(tree.query(xyz[ok],distance_upper_bound=2*CELL)[0])
    if ok.sum()<3200:
        return

    # Visit first and last usable origins and progressively denser lattice starts.
    # Reverse only the column direction. The output always grows to the right.
    tried = set()
    for step in (20,10,5):
        for trans in (0,1):
            good = ok.T if trans else ok
            if good.shape[0]<40 or good.shape[1]<80:
                continue
            z = np.pad((~good).cumsum(0).cumsum(1),((1,0),(1,0)))
            bad = z[40:,80:]+z[:-40,:-80]-z[40:,:-80]-z[:-40,80:]
            a,b = np.where(bad==0)
            if not len(a):
                continue
            take = (a%step==0)&(b%step==0)
            take[[0,-1]] = True
            for row,col in zip(a[take],b[take]):
                if (row,col,trans) in tried:
                    continue
                tried.add((row,col,trans))
                q = (xyz.swapaxes(0,1) if trans else xyz)[row:row+40,col:col+80]
                for reverse in (0,1):
                    p = q[:,::-1] if reverse else q
                    box = bounds(p[:,:40].astype(float),1)
                    keys = {'1_'+'_'.join(map(str,pos)) for pos in cover(*box)}
                    if keys.issubset(pins):
                        yield p.copy(), row, col, trans, reverse, step, keys
                        return


def select(work):
    points, used = prior_geometry(work)
    pins = prior_pins()
    tree = cKDTree(np.concatenate(points))
    output = work/'f'
    output.mkdir()
    rows = []
    eligible = 0
    for rank,source,grid in sources(work/'graph-cache',used):
        eligible += 1
        found = next(sample(grid,tree,pins),None)
        if found is None:
            continue
        p,row,col,trans,reverse,step,keys = found
        name = f'fresh_{len(rows):03d}'
        dest = output/name
        dest.mkdir()
        k = np.zeros((40,80),bool)
        k[:,:40] = True
        np.savez(dest/'arrays.npz',P=p,K=k,S=~k,V=np.ones_like(k))
        rows.append(dict(case=name,source=source,rank=rank,transpose=trans,reverse=reverse,
                         row=row,col=col,step=step,chunks=len(keys),zmin=float(p[...,2].min()),
                         zmax=float(p[...,2].max()),digest=digest(p.tobytes()),
                         start_sha256=digest(p[:,:40].tobytes())))
        points.append(p.reshape(-1,3))
        tree = cKDTree(np.concatenate(points))
    if eligible!=157 or len(rows)!=43 or len({r['source'] for r in rows})!=43:
        raise ValueError('unexpected candidate inventory')
    save(output/'manifest.csv',rows)
    print('Selected',len(rows),'windows on',eligible,'unused eligible source meshes')


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    select(parser.parse_args().work.resolve())
