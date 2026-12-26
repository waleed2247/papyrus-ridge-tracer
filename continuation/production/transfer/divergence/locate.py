"""Locate a split between two registered grids without loading a reference or CT."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np


def read(path,key=None):
    if path.is_dir():
        if key is not None:
            raise ValueError('a key is only for NPZ input')
        import tifffile
        meta = json.loads((path/'meta.json').read_text())
        if not isinstance(meta,dict) or meta.get('format')!='tifxyz':
            raise ValueError('expected TIFXYZ metadata')
        scale = np.asarray(meta.get('scale'))
        if (scale.shape!=(2,) or scale.dtype.kind not in 'fiu'
                or not np.isfinite(scale).all() or not (scale>0).all()):
            raise ValueError('expected two positive TIFXYZ scale entries')
        axes = [tifffile.imread(path/(c+'.tif')) for c in 'xyz']
        if any(a.dtype!=axes[0].dtype or a.ndim!=2 for a in axes):
            raise ValueError('expected matching single-plane XYZ TIFFs')
        return np.stack(axes,-1),meta
    if path.suffix=='.npz' and key:
        with np.load(path,allow_pickle=False) as z:
            if key not in z.files:
                raise ValueError('missing NPZ key')
            return z[key],{}
    if path.suffix=='.npy' and key is None:
        return np.load(path,allow_pickle=False),{}
    raise ValueError('supply a TIFXYZ directory, NPY, or NPZ with its explicit key')


def rectangle(x):
    if (x.ndim!=3 or x.shape[2]!=3 or x.dtype.kind!='f' or x.dtype.itemsize not in (4,8)
            or not np.isfinite(x).all()):
        raise ValueError('expected finite float32/64 rows × columns × XYZ')
    valid = (x>=0).all(2)
    if not valid.any() or not (x[~valid]==-1).all():
        raise ValueError('expected nonnegative XYZ or complete -1 padding triplets')
    i,j = np.where(valid)
    r,c = int(i.min()),int(j.min())
    reg = x[r:i.max()+1,c:j.max()+1]
    if reg.shape[0]*reg.shape[1]!=len(i):
        raise ValueError('holes or irregular footprint')
    return reg.astype(float),[r,c]


def normal(q):
    for axis in (0,1):
        edges = np.diff(q,axis=axis).swapaxes(axis,0)
        if not ((edges[1:]*edges[:-1]).sum(-1)>0).all():
            raise ValueError('collapsed or reversed grid line')
    a,b,c,d = q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]
    if not ((np.cross(b-a,c-a)*np.cross(c-a,d-a)).sum(2)>0).all():
        raise ValueError('collapsed or folded triangle pair')
    n = np.cross(*np.gradient(q,axis=(0,1)))
    if np.linalg.norm(n,axis=2).min()<=1e-8:
        raise ValueError('degenerate grid normal')
    return n


def locate(first,second,seed_columns,spacing,trim_padding=False):
    """First grid supplies the normals. Output indices refer to the valid rectangle."""
    if (not isinstance(seed_columns,int) or seed_columns<2
            or not np.isfinite(spacing) or spacing<=0):
        raise ValueError('use at least two seed columns and positive finite voxel spacing')
    a,oa = rectangle(first)
    b,ob = rectangle(second)
    if not trim_padding and (oa!=ob or first.shape!=second.shape):
        raise ValueError('padding mismatch, check registration before using --trim-padding')
    k = seed_columns
    if (a.shape!=b.shape or a.shape[0]<11 or a.shape[1]-k<11
            or not np.array_equal(a[:,:k],b[:,:k])):
        raise ValueError('need matching grids, identical left seed and at least 11 × 11 growth')
    with np.errstate(over='raise',invalid='raise',divide='raise'):
        n,m = normal(a),normal(b)
        dot = (n[:,k:]*m[:,k:]).sum(2)
        if any(not (np.median(dot,axis=axis)>0).all() for axis in (0,1)):
            raise ValueError('incompatible growth orientation')
        gap = abs(((b-a)*n).sum(2)/np.linalg.norm(n,axis=2))[:,k:]
    windows = np.lib.stride_tricks.sliding_window_view(gap,(11,11))
    med = np.stack([np.median(w,axis=(1,2)) for w in windows])
    peak = med.max(axis=0)
    crossed = np.flatnonzero(peak>=spacing/2)
    j = int(crossed[0] if crossed.size else peak.argmax())
    r,c = int(med[:,j].argmax())+5,j+k+5
    def candidate(q,origin):
        return dict(source_row=origin[0]+r,source_col=origin[1]+c,xyz=q[r,c].tolist())
    return dict(row=r,col=c,crossed=bool(crossed.size),
                status='threshold_crossing' if crossed.size else 'maximum_only',
                median_gap_voxels=float(peak[j]),threshold_voxels=spacing/2,
                first=candidate(a,oa),second=candidate(b,ob))


def run(first,second,seed_columns,spacing,first_key=None,second_key=None,trim_padding=False):
    a,x = read(first,first_key)
    b,y = read(second,second_key)
    if x and y:
        if not np.allclose(x['scale'],y['scale'],rtol=1e-6,atol=0):
            raise ValueError('TIFXYZ scales differ')
        for field in ('volume','level'):
            if field in x and field in y and str(x[field])!=str(y[field]):
                raise ValueError('TIFXYZ '+field+' differs')
    return locate(a,b,seed_columns,spacing,trim_padding)


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('first',type=Path,help='normal source, same orientation as second')
    cli.add_argument('second',type=Path)
    cli.add_argument('--first-key',help='required for NPZ')
    cli.add_argument('--second-key',help='required for NPZ')
    cli.add_argument('--seed-columns',type=int,required=True,help='width of checked left band')
    cli.add_argument('--spacing',type=float,required=True,help='nominal sheet-to-sheet distance in voxels')
    cli.add_argument('--trim-padding',action='store_true',help='compare aligned rectangles despite different exterior padding')
    try:
        print(json.dumps(run(**vars(cli.parse_args())),indent=2,allow_nan=False))
    except (ValueError, OSError, FloatingPointError) as e:
        cli.error(str(e))
