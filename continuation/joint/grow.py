"""Grow a right edge in PHerc0332 L2 coordinates from a 40 by 40 TIFXYZ seed."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

import numpy as np
import tifffile

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / 'fibers/coverage/rescue/external'
sys.path[:0] = [str(ROOT), str(EXT)]
import edge
from candidate import solve
from guide import choose
from predict332 import CELL, digest

SCAN = '20251211183505'
SHAPE = (4199, 1971, 1971)


def read_seed(folder):
    meta = json.loads((folder/'meta.json').read_text())
    if (str(meta.get('volume')) != SCAN or meta.get('level') != 2 or
            np.shape(meta.get('scale')) != (2,) or
            not np.allclose(meta['scale'], [1/CELL]*2, atol=1e-6)):
        raise ValueError('expected PHerc0332 volume, level 2, nominal 47.46 µm scale')
    a = [tifffile.imread(folder/(axis+'.tif')) for axis in 'xyz']
    if any(v.shape!=(40,40) or v.dtype!=np.float32 for v in a):
        raise ValueError('expected three float32 40x40 TIFFs')
    b = np.stack(a,-1)
    if not ((b>0)&(b<2*np.array(SHAPE[::-1]))).all():
        raise ValueError('invalid coordinates or missing seed')
    for ax in (0,1):
        pitch = np.linalg.norm(np.diff(b,axis=ax),axis=-1)
        if pitch.min() <= 0 or not .75*CELL <= np.median(pitch) <= 1.25*CELL or pitch.max() > 3*CELL:
            raise ValueError('seed sampling inconsistent with nominal step')
    return b


def write_mesh(folder, xyz):
    q = np.asarray(xyz, dtype='<f4')
    if (q.shape not in ((40,40,3),(40,80,3)) or not np.isfinite(q).all() or
            not ((q>0)&(q<2*np.array(SHAPE[::-1]))).all()):
        raise ValueError('invalid output mesh')
    folder.mkdir()
    for i,axis in enumerate('xyz'):
        tifffile.imwrite(folder/(axis+'.tif'), q[...,i], metadata=None)
    reread = np.stack([tifffile.imread(folder/(axis+'.tif')) for axis in 'xyz'],-1)
    if reread.tobytes() != q.tobytes():
        raise ValueError('TIFXYZ round trip changed coordinates')
    meta = dict(format='tifxyz', type='seg', volume=SCAN, level=2, scale=[1/CELL]*2,
                bbox=[q.min((0,1)).tolist(),q.max((0,1)).tolist()],
                voxel_size_um=9.596, xyz_sha256=digest(q.tobytes()))
    (folder/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta['xyz_sha256']


def crop(folder, seed):
    # Exact PHerc0332 L3 v2 Zarr layout. Missing chunks are errors.
    m = json.loads((folder/'.zarray').read_bytes())
    expected = dict(zarr_format=2, shape=list(SHAPE), chunks=[128]*3, order='C',
                    dtype='|u1', compressor=None, filters=None, dimension_separator='/')
    if any(k not in m or m[k]!=v for k,v in expected.items()):
        raise ValueError('unexpected level-3 Zarr format')
    lo, hi = edge.bounds(seed.astype(float), 1)
    if (lo<0).any() or (hi>=SHAPE).any() or np.prod(hi-lo+1)>64_000_000:
        raise ValueError('crop outside supported range')
    ct = np.empty(tuple(hi-lo+1), np.uint8)
    for pos in edge.cover(lo, hi):
        path = folder.joinpath(*map(str,pos))
        if path.stat().st_size != 128**3:
            raise ValueError('wrong chunk size')
        raw = np.memmap(path, dtype='u1', mode='r', shape=(128,)*3)
        base = np.array(pos)*128
        a,b = np.maximum(lo,base),np.minimum(hi+1,base+128)
        ct[tuple(map(slice,a-lo,b-lo))] = raw[tuple(map(slice,a-base,b-base))]
    return ct,lo


def grow(seed, zarr, dest, mode='joint', point=None):
    """Generate a single mesh. An optional guide selects among complete fits."""
    band = read_seed(seed)
    ct,lo = crop(zarr,band)
    b = band.astype(float)
    meshes = {}
    def combine(extension):
        return np.concatenate((band,extension),axis=1).astype('<f4')
    if point is not None:
        if mode!='guided' or np.shape(point)!=(3,) or not np.isfinite(point).all():
            raise ValueError('expected one finite XYZ landmark in guided mode')
        xyz = (np.asarray(point)[::-1]-.5)/2-lo
        if not ((xyz>=0)&(xyz<ct.shape)).all():
            raise ValueError('landmark outside CT crop')
    if mode in ('wide','pilot','guided'):
        edge.CELL = CELL
        f,_,n = edge.frame(b)
        t = edge.tensors(ct,f,n)
        if mode!='wide':
            pilot, ok = edge.march(b[:,:-8],8,t,lo,2,f,n)
            err = np.linalg.norm(pilot[:,:,-1]-b[None,:,-1],axis=-1).mean(axis=1)
            err[~ok.all(axis=(1,2))]=np.inf
            if not np.isfinite(err).any():
                raise ValueError('pilot outside crop')
        offers,valid = edge.march(b,40,t,lo,2,f,n)
        if mode!='wide':
            index = int(np.argmin(err))
            if not valid[index].all():
                raise ValueError('pilot left crop')
            meshes['pilot']=combine(offers[index])
        if mode!='pilot':
            if valid[3].all():
                meshes['wide']=combine(offers[3])
            elif mode=='guided':
                print('wide declined, omitting it',file=sys.stderr)
            else:
                raise ValueError('wide left crop')
    if mode in ('joint','guided'):
        try:
            meshes['joint']=combine(solve(b,ct,lo,2))
        except ValueError as exc:
            if mode!='guided' or str(exc) not in ('growth outside CT tensor crop','no CT gradient support'):
                raise
            print('joint declined, omitting it',file=sys.stderr)
    if mode=='guided':
        if point is None:
            raise ValueError('missing guide')
        mode,distances = choose(meshes,point)
        print('L2 distances',json.dumps(distances,sort_keys=True))
    print('selected',mode)
    return write_mesh(dest,meshes[mode])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for name in ('seed_tifxyz','level3_zarr','destination'):
        parser.add_argument(name,type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--method',choices=['joint','wide','pilot'],default='joint')
    group.add_argument('--guide',nargs=3,type=float,metavar=('X','Y','Z'))
    a = parser.parse_args()
    print(grow(a.seed_tifxyz, a.level3_zarr, a.destination,
               'guided' if a.guide else a.method,a.guide))
