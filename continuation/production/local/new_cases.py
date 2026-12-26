"""Rebuild three nonleaderboard PHerc. 139 windows with the public benchmark code.

Run from continuation/production/local after obtaining the pinned solver and
original four public mesh directories. Only case metadata, surface geometry
and existing layout settings are used. Neither solver predictions nor error
labels enter the selection or construction.
"""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import binary_erosion
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from edge_grid import bounds, cover
from generate_cases import check_source, digest, prepare_mesh


ORIGINS = {'F': (56, 347, 1013), 'G': (58, 893, 1044), 'H': (59, 903, 966)}
NAMES = {t: f'0139_w{n:03d}__07_extend_side_k40_s320__{t}' for t,(n,_,_) in ORIGINS.items()}
SPEC = {'kind':'extend', 'layout':'side', 'known':40, 'size':320}


def previous(up, name, frame, high, wide):
    """Measure overlap against rectangular context frames and actual target masks."""
    metadata = [json.loads(s)['case'] for s in
                (up/'docs/results/scores.jsonl').read_text().splitlines()]
    if len(metadata)!=80:
        raise ValueError('unexpected benchmark inventory')
    spacing = {i['spacing_vox'] for i in metadata if i['surface']==name}
    if len(spacing)!=1:
        raise ValueError('inconsistent winding spacing')
    old = np.zeros((high,wide), bool)
    target = np.zeros_like(old)
    large = np.zeros_like(old)
    for i in metadata:
        if i['surface']!=name:
            continue
        r,c = i['origin']
        n,size = i['extent'],i['case']['size']
        pad=(n-size)//2
        old[r:r+n,c:c+n]=True
        target[r+pad:r+pad+size,c+pad:c+pad+size]=True
        if size==320:
            large[r+pad:r+pad+size,c+pad-40:c+pad+size]=True
    return spacing.pop(),old[frame],target[frame],large[frame]


def arrays_sha(a):
    return sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def build(up, mesh, out):
    pins = check_source(up)
    prepare_mesh(up,mesh,pins,offline=True)
    sys.path[:0] = [str(up),str(up/'benchmark')]
    import bench
    import torch
    torch.set_num_threads(1)
    config=yaml.safe_load((up/'benchmark/cases.yaml').read_text())
    if config['cases'][7]!=SPEC or bench.extent(SPEC)!=424:
        raise ValueError('layout mismatch')
    out.mkdir()
    (out/'cases').mkdir()
    inventory=[]
    ct={}
    for trial,(w,r,c) in ORIGINS.items():
        tag=f'0139_w{w:03d}'
        sf,=[s for s in config['surfaces'] if s['name']==tag]
        if sf['pitch_um']!=9.362 or bench.CELL_UM!=47.46:
            raise ValueError('unexpected voxel pitch or cell size')
        q,v,_=bench.tifxyz.read(mesh/f'w{w}')
        p,v,_,_=bench._to_model_grid(q,v,{},bench.CELL_UM/sf['pitch_um'])
        frame=np.s_[r:r+424,c:c+424]
        if v[frame].shape!=(424,424) or not binary_erosion(v,iterations=2)[frame].all():
            raise ValueError('unsupported frame')
        n=bench.normals(bench.as_t(p,'cpu',torch.float64),bench.as_t(v,'cpu',torch.bool),None).numpy()
        known,growth=bench.layout(424,SPEC,np.random.default_rng(0))
        if (int(known.sum())!=12800 or int(growth.sum())!=102400 or
            not known[52:372,12:52].all() or not growth[52:372,52:372].all()):
            raise ValueError('wrong layout')
        arr=dict(P=p[frame].astype('<f4'), N=n[frame].astype('<f4'),V=v[frame],K=known,S=growth)
        if (not np.isfinite(arr['P']).all() or not (arr['P']>0).all()
            or not np.allclose(np.linalg.norm(arr['N'][growth],axis=1),1,atol=1e-6,rtol=0)):
            raise ValueError('bad reference')
        spacing,old,target,large=previous(up,tag,frame,*v.shape)
        if large[known|growth].any():
            raise ValueError('long-case overlap')
        name=NAMES[trial]
        info=dict(name=name,surface=tag,set='supplementary',kind='extend',case=SPEC,location=trial,
                  origin=[r,c],extent=424,spacing_vox=spacing,pitch_um=sf['pitch_um'],
                  known_cells=12800,target_cells=102400,
                  target_mm2=round(102400*(bench.CELL_UM/1000)**2,2),methods=['G'])
        seed=arr['P'][known].reshape(320,40,3)
        ct[name]=sorted('_'.join(map(str,(2,*pos))) for pos in cover(*bounds(seed.astype(float),2)))
        d=out/'cases'/name
        d.mkdir()
        (d/'case.json').write_text(json.dumps(info,indent=1)+'\n')
        np.savez_compressed(d/'arrays.npz',**arr)
        row=dict(trial=trial,case=name,row=r,col=c,spacing_vox=spacing,ct_count=len(ct[name]),
                 prior_long_intersection=int(large[known|growth].sum()),
                 prior_frame_intersection=int(old[known|growth].sum()),
                 prior_target_intersection=int(target[growth].sum()),
                 sha256=digest(arr),seed_sha256=arrays_sha(seed),normals_sha256=arrays_sha(arr['N']))
        inventory.append(row)
        print(trial,row,flush=True)
        del n,p,v
    with (out/'inventory.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(inventory[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(inventory)
    (out/'ct-keys.json').write_text(json.dumps(ct,indent=2,sort_keys=True)+'\n')
    frozen=HERE/'inventory.csv'
    if frozen.is_file() and frozen.read_bytes()!=(out/'inventory.csv').read_bytes():
        raise ValueError('different mesh, origin or seed digest')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for key in ('up','mesh','out'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    build(args.up.resolve(),args.mesh.resolve(),args.out.resolve())
