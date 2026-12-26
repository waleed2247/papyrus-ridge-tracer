"""Generate all five PHerc. 139 proposals from the fitted grids alone."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np
from repair import proposal

NAMES=['0139_'+a+'__07_extend_side_k40_s320__'+b for a,b in
       [('w056','L0'),('w057','L1'),('w057','L0'),('w058','L0'),('w058','L1')]]
SMOOTH=('smooth','second-smooth','C-smooth-fit','D-smooth-fit','E-smooth-fit')
REGION=np.s_[52:372,12:372]


def read(path,complete):
    with np.load(path,allow_pickle=False) as f:
        x,v=f['Q'],f['VQ']
    mask=np.zeros((424,424),bool)
    mask[REGION]=True
    if (x.dtype!=np.dtype('<f4') or v.dtype!=bool or v.shape!=mask.shape or
            x.shape!=mask.shape+(3,) or not np.isfinite(x).all() or (v&~mask).any() or
            (complete and not np.array_equal(v,mask)) or not (x[v]>0).all() or not (x[~v]==-1).all()):
        raise ValueError('invalid layout '+str(path))
    return x,v


def predict(work,output):
    output.mkdir()
    records=[]
    for trial,folder,name in zip('ABCDE',SMOOTH,NAMES,strict=True):
        path=name+'.npz'
        q,v=read(work/folder/path,True)
        w,_=read(work/'fits/wide'/path,False)
        t,_=read(work/'fits/transport'/path,False)
        grid,log=proposal(q[REGION],w[REGION],t[REGION])
        q[REGION]=grid
        records.append(dict(trial=trial,case=name,**log,xyz_sha256=sha256(q[v].tobytes()).hexdigest()))
        np.savez_compressed(output/path,Q=q,VQ=v)
    with (output/'predictions.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=records[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    predict(args.work,args.output)
