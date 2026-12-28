"""Write a separate 11x11 candidate surface. Never alter an input TIFXYZ."""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import sys

import numpy as np
import tifffile
from surface import complete, known, INSIDE

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'production/local/native'))
import grow_io


def weights(guide):
    name=f'map-{int(guide)}.npy'
    target=HERE/name
    expected=json.loads((HERE/'lock.json').read_text())[name]
    if sha256(target.read_bytes()).hexdigest()!=expected:
        raise ValueError('unexpected map')
    return np.load(target,allow_pickle=False)


def safety(q,step):
    """Post-test local checks. No sheet identity, recto or global guarantee."""
    a=np.asarray(q,float)
    if a.shape!=(11,11,3) or not np.isfinite(a).all() or (a<0).any():
        raise ValueError('invalid output')
    edges=np.r_[np.linalg.norm(np.diff(a,axis=0),axis=-1).ravel(),
                np.linalg.norm(np.diff(a,axis=1),axis=-1).ravel()]*step
    lo,med,hi=np.percentile(edges,[0,50,100])
    if not 130<=med<=200 or lo<.5*med or hi>1.5*med:
        raise ValueError('spacing outside working range')
    u,v,w,x=a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]
    n=np.stack([np.cross(v-u,w-u),np.cross(w-u,x-u)],2)
    length=np.linalg.norm(n,axis=-1)
    if length.min()*step**2 < .3*med**2:
        raise ValueError('nearly collapsed cell')
    normals=n/length[...,None]
    if (np.sum(normals[:,:,0]*normals[:,:,1],-1)<=0).any():
        raise ValueError('folded quad')
    mean=normals.mean(axis=2)
    if ((mean[:-1]*mean[1:]).sum(-1)<=0).any() or ((mean[:,:-1]*mean[:,1:]).sum(-1)<=0).any():
        raise ValueError('abrupt orientation change')
    return [float(lo),float(med),float(hi)]


def candidate(tile, pitch, guide=None, gaps_only=False):
    if not np.isfinite(pitch) or pitch<=0:
        raise ValueError('voxel pitch required in micrometres')
    use=guide is not None
    x=np.array(tile,dtype=np.float32,copy=True)
    if x.shape!=(11,11,3):
        raise ValueError('tile must be 11x11')
    x[INSIDE]=-1
    if use:
        if np.shape(guide)!=(3,):
            raise ValueError('guide must be one native XYZ position')
        x[5,5]=guide
    q=complete(x[None],weights(use),use)[0]
    if not np.array_equal(x[known(use)],q[known(use)]):
        raise ValueError('fixed vertices changed')
    if gaps_only:
        from gaps import constrain
        if use:
            raise ValueError('Gap-only mode cannot use a guide')
        q=constrain(tile,q)
    return q,safety(q,pitch)


def emit(folder,q,scale,scan,level,pitch):
    path=folder/'candidate.tifxyz'
    path.mkdir()
    for i,axis in enumerate('xyz'):
        tifffile.imwrite(path/(axis+'.tif'),q[...,i],metadata=None)
    meta=dict(format='tifxyz',type='seg',scale=list(scale),volume_id=scan,
              level=level,pitch_um=pitch,bbox=[q.min((0,1)).tolist(),q.max((0,1)).tolist()])
    (path/'meta.json').write_text(json.dumps(meta,indent=2,allow_nan=False)+'\n')
    check=grow_io.read(path,volume=scan,level=level,pitch_um=pitch)
    if not np.array_equal(check.xyz,q):
        raise ValueError('readback failed')
    return check.sha256


def run(mesh,out,center,scan,level,pitch_um,checked_rim,replace=False,guide=None,gaps_only=False):
    if not checked_rim or not str(scan).strip() or level<0:
        raise ValueError('check both rings in CT first and identify the scan')
    base={'20230205180739':7.91,'20251217075048':2.399}.get(str(scan))
    if base and (level!=0 or not np.isclose(pitch_um,base,atol=0,rtol=1e-5)):
        raise ValueError('use native level 0 and its voxel pitch for this scan')
    src=grow_io.read(mesh,volume=scan,level=level,pitch_um=pitch_um)
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(src.path):
        raise ValueError('use a new folder outside the source')
    r,c=center
    if min(r,c)<5 or r+5>=src.xyz.shape[0] or c+5>=src.xyz.shape[1]:
        raise ValueError('centre too close to grid edge')
    tile=src.xyz[r-5:r+6,c-5:c+6]
    filled=int(np.sum((tile[INSIDE]>=0).all(-1)))
    if gaps_only and (replace or guide is not None):
        raise ValueError('Use --gaps-only alone, without --replace or --guide')
    if filled and not replace and not gaps_only:
        raise ValueError('interior contains data. Use --replace only for a suspect region')
    for name,arr in src.channels.items():
        if Path(name).stem.lower()=='mask' and (arr[r-5:r+6,c-5:c+6]==0).any():
            raise ValueError('protected mask')
    q,edges=candidate(tile,pitch_um,guide,gaps_only)
    out.mkdir(parents=True)
    digest=emit(out,q,src.scale,scan,level,pitch_um)
    log=dict(source_files_sha256=src.files,source_xyz_sha256=src.sha256,candidate_xyz_sha256=digest,
             source_center_rc=list(center),source_top_left_rc=[r-5,c-5],guide_xyz=guide,
             valid_interior_replaced=0 if gaps_only else filled,gaps_only=gaps_only,scan=scan,level=level,um_per_voxel=pitch_um,
             stored_order='row, column, XYZ',edge_um_min_median_max=edges,
             omitted_channels=sorted(src.channels),
             status='REVIEW ONLY. Check CT and writing face. Source file unchanged.')
    (out/'review.json').write_text(json.dumps(log,indent=2,allow_nan=False)+'\n')
    return log


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mesh',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--center',type=int,nargs=2,metavar=('ROW','COLUMN'),required=True)
    p.add_argument('--scan',required=True)
    p.add_argument('--level',type=int,required=True)
    p.add_argument('--pitch-um',type=float,required=True,help='micrometres per voxel at that level')
    p.add_argument('--checked-rim',action='store_true',required=True)
    p.add_argument('--gaps-only',action='store_true',help='Fill only one isolated missing component, preserving every existing vertex')
    p.add_argument('--replace',action='store_true')
    p.add_argument('--guide',type=float,nargs=3,metavar=('X','Y','Z'))
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
