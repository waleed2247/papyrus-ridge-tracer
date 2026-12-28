"""Read-only scan-block clearance audit. Never opens CT or mesh files.

Use check(n, xyz, pad_um) with native XYZ voxel coordinates and a physical
bound on additional axis-wise sampling. The returned lower bound applies
to the entire enclosing box after reserving trilinear interpolation support.
This does not check registration accuracy, channel labels or previous work
outside the frozen file manifest.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse, json
import numpy as np
from scipy.spatial import cKDTree

INDEX=Path(__file__).resolve().parent/'prior.tsv'
LOCK='e5c4e178685fa3151fb3a60ede91b765170457c36505ab8372822fedb43d9efb'
PITCH=(9.362,2.399,1.129)
SHAPE=np.asarray([[5784,5784,19390],[23891,23891,74568],[20284,22078,46721]])

@lru_cache(maxsize=1)
def _tables():
    data=INDEX.read_bytes()
    if sha256(data).hexdigest()!=LOCK:raise ValueError('wrong prior index')
    keys=[[],[],[]]
    for line in data.decode('ascii').splitlines():
        n,z,y,x=map(int,line.split()[0].split('/'))
        keys[n].append((x,y,z))
    out=[]
    for n,rows in enumerate(keys):
        if len(rows)!=(674,3886,7384)[n] or len(set(rows))!=len(rows):
            raise ValueError('missing or repeated key')
        blocks=np.asarray(rows,dtype='int64')
        centres=128.*blocks+63.5
        out.append((blocks,centres,cKDTree(centres)))
    return out

def check(n,xyz,pad_um=0.):
    """XYZ level zero in frame n (0 coarse, 1 middle, 2 fine).
    Nonpositive clearance or out of bounds means fail. Add explicit physical
    margins in the caller if required. Invalid coordinates raise ValueError.
    """
    pts=np.asarray(xyz,dtype=float)
    if type(n) not in (int,np.int64) or n not in (0,1,2):
        raise ValueError('unknown frame')
    if not pts.size or pts.ndim<1 or pts.shape[-1]!=3 or not np.isfinite(pts).all() or (pts<0).any():
        raise ValueError('expected finite, nonnegative XYZ')
    if not np.isscalar(pad_um) or not np.isfinite(pad_um) or pad_um<0:
        raise ValueError('invalid margin')
    pts=pts.reshape(-1,3)
    # Include floor and next integer voxel at upper bound, including
    # zero-weight corner at an exact integer. Closed voxel cells span ±0.5.
    low=np.floor(pts.min(axis=0)-pad_um/PITCH[n])
    high=np.floor(pts.max(axis=0)+pad_um/PITCH[n])+1
    if (low<0).any() or (high>=SHAPE[n]).any():
        return dict(ok=False,reason='out_of_bounds',mm=None,nearest=None)
    blocks,centres,tree=_tables()[n]
    centre=(low+high)*.5
    half=(high-low+1)*.5+64
    d0,near=tree.query(centre)
    estimate=np.linalg.norm(np.maximum(0.,np.abs(centres[near]-centre)-half))
    # Every Euclidean-nearest block lies inside the query radius by
    # Minkowski's inequality. Closed cells touching have zero clearance.
    cand=np.asarray(tree.query_ball_point(centre,float(estimate+np.linalg.norm(half)+1.e-8)),dtype='int64')
    dist=np.linalg.norm(np.maximum(0.,np.abs(centres[cand]-centre)-half),axis=-1)
    best=int(np.argmin(dist))
    mm=float(dist[best]*PITCH[n]*.001)
    return dict(ok=mm>0,reason='clear' if mm>0 else 'touch_or_overlap',
                mm=mm,nearest='/'.join(map(str,(n,*blocks[cand[best]][::-1]))))

def audit(n,xyz,pad_um=0.):
    return check(n,xyz,pad_um)

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Check a supplied JSON array of native XYZ positions. No CT is read.')
    p.add_argument('n',type=int,choices=range(3));p.add_argument('file',type=Path)
    p.add_argument('--pad-um',type=float,default=0.)
    args=p.parse_args()
    print(json.dumps(check(args.n,json.loads(args.file.read_text()),args.pad_um),allow_nan=False))
