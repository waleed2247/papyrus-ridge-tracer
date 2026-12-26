"""Use one checked XYZ to keep or localise a CT correction. No trajectory input."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import json
import numpy as np
from scipy import ndimage as ndi
import tifffile

from surface import U, V, RAD
from trial import assess
from fit import check_write


def grid(path):
    return np.stack([tifffile.imread(path/(k+'.tif')) for k in 'xyz'], -1)


def point_distance(q, point):
    """Distance to a one-voxel sampling of the original bilinear chart."""
    coords = np.indices((601,601),dtype='f')/5.
    mask = q[...,0] > 0
    val = np.where(mask[...,None], q, np.nan)
    d = sum((ndi.map_coordinates(a,coords,order=1)-v)**2
            for a,v in zip(np.moveaxis(val,-1,0), point))
    return float(np.sqrt(np.nanmin(d)))


def frame(q):
    mask = q[...,0] > 0
    p = q[mask].astype(float)-q[60,60]
    uv = np.stack([U[mask],V[mask]],-1)
    b = np.linalg.lstsq(uv,p,rcond=None)[0]
    err = p-uv@b
    n = np.linalg.eigh(err.T@err)[1][:,-1]
    basis = b-(b@n)[:, None]*n
    if np.max(abs(basis@basis.T-np.eye(2))) > 2.e-5:
        raise ValueError('Expected the original single-point chart')
    return basis


def localise(q, alt, point):
    if not np.array_equal(q>0, alt>0) or not np.array_equal(q[60,60],alt[60,60]):
        raise ValueError('Different footprint or centre')
    a,b = point_distance(q,point),point_distance(alt,point)
    info = dict(base_distance=a, other_distance=b)
    if b>3.5 or a-b<2.0:
        return q, dict(info, decision='keep')
    seed = q[60,60].astype(float)
    d = frame(q)@(point-seed)
    length = np.linalg.norm(d)
    if length<50:
        return q, dict(info, decision='short')
    x,y = d/length
    along = U*x+V*y
    across = np.abs(V*x-U*y)
    def ramp(t):
        r = np.clip(t,0.,1.)
        return r*r*(3-2*r)
    # Full correction within a 0.75 mm lane. Taper to zero 0.94 mm from the ray.
    alpha = ramp((100-across)/60)*ramp((along-10)/50)
    out = (q.astype(float)+alpha[...,None]*(alt.astype(float)-q)).astype('<f4')
    g = assess(out,seed)
    if g['edge_vox_max']>13 or g['max_dihedral_deg']>55 or g['p99_dihedral_deg']>20:
        return q, dict(info, decision='refuse')
    return out,dict(info,decision='edit')


def apply(folder,guides,dest):
    dest.mkdir()
    rows=[]
    with guides.open() as stream:
        for i,row in enumerate(csv.DictReader(stream),1):
            if int(row['nr'])!=i:
                raise ValueError('Unexpected case order')
            p=np.array([int(row[k]) for k in 'xyz'])
            name=f'{i:02d}.tifxyz'
            q=grid(folder/'base'/name)
            out,info=localise(q,grid(folder/'recovered'/name),p)
            record=dict(nr=i,**info,changed=int(np.any(q!=out,axis=2).sum()),
                        xyz=check_write(dest/name,q[60,60],out))
            rows.append(record)
    (dest/'guide.json').write_text(json.dumps(rows,indent=2)+'\n')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for arg in ('folder','guides','dest'):
        cli.add_argument(arg,type=Path)
    a=cli.parse_args()
    apply(a.folder,a.guides,a.dest)
