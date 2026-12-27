"""Post-run audit of trilinear stencils touching verified sparse blocks on 1667.

Reports exposure to Zarr's fill rule, including neighbours with zero interpolation
weight. Does not infer how many voxels of tissue are missing inside existing blocks.
"""
import json
from pathlib import Path
import sys
import numpy as np

from refine import ct, HERE, frame, DEPTH
from predict_new import inputs,receipt
from score_new import centroids


def audit(run,cache):
    if receipt(run)!=json.loads((HERE/'receipt.json').read_text()):
        raise ValueError('wrong run')
    _,rows=inputs(run)
    folder=ct._folder('1667',cache)
    sparse=np.zeros((np.array(ct.SHAPE_ZYX['1667'])+ct.SIDE-1)//ct.SIDE,dtype=bool)
    for flag in folder.glob('*.sparse'):
        if flag.with_suffix('.u8').read_bytes()!=bytes(ct.SIDE**3):
            raise ValueError('inconsistent sparse flag')
        sparse[tuple(map(int,flag.stem.split('_')))]=True
    def touches(xyz):
        a=np.floor((xyz.reshape(-1,3)[:,::-1]+.5)/4-.5).astype(int)
        hit=np.zeros(len(a),bool)
        for d in np.ndindex((2,2,2)):
            hit|=sparse[tuple(((a+d)//ct.SIDE).T)]
        return int(hit.sum())
    base=np.load(run/'base.npy',allow_pickle=False)
    moved=np.load(run/'aligned.npy',allow_pickle=False)
    reports=json.loads((run/'diagnostics.json').read_text())
    totals=dict(tiles=0,withheld=0,profile_samples=0,base_centroids=0,aligned_centroids=0)
    for i,row in enumerate(rows):
        if row['scroll']!='1667':continue
        q=base[i]
        normal,a,b=frame(q)
        u=np.stack([0*a,36*a,-36*a,36*b,-36*b],axis=-2)
        loc=q[:,:,None,None,:]+(DEPTH[None,None,:,None,None]*normal[:,:,None,None,:]
               +u[:,:,None,:,:])/ct.PITCH_UM['1667']
        n=touches(loc)
        old,new=touches(centroids(q)),touches(centroids(moved[i]))
        if not (n or old or new):continue
        totals['tiles']+=1
        totals['withheld']+=int(bool(reports[i]['flags']))
        totals['profile_samples']+=n
        totals['base_centroids']+=old
        totals['aligned_centroids']+=new
    print(json.dumps(totals,sort_keys=True))


if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
