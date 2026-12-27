"""Non-overlapping 11 by 11 samples. Eligibility is fixed before any fit."""
from pathlib import Path
import csv
import sys
import numpy as np
from scipy.ndimage import minimum_filter
from read_gp import SITES,load
import read1667

def select(valid):
    good = minimum_filter(valid.astype('u1'),size=11,mode='constant')[5:-5,5:-5]
    sizes = np.array([[good[i::11,j::11].sum() for j in range(11)] for i in range(11)])
    i,j = np.unravel_index(sizes.argmax(),sizes.shape)
    y,x = np.nonzero(good[i::11,j::11])
    return 11*y+i,11*x+j

def make(folder, dest):
    dest.mkdir(parents=True,exist_ok=False)
    groups = dict(train=[],paris=[],interior=[])
    fields = ['set','segment','row','column']
    with (dest/'index.csv').open('x',newline='') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(fields)
        for index,site in enumerate([*SITES,'1667']):
            if site=='1667':
                a,mask=read1667.read(folder/'mesh1667')
                offset=(128,6000)
                split='interior'
            else:
                a=load(site,folder/'meshgp')
                mask=np.load(folder/'masks'/site/'keep.npy',allow_pickle=False)
                offset=(0,0)
                split='train' if index<3 else 'paris'
            if mask.dtype!=bool or mask.shape!=a.shape[:2]:
                raise ValueError('wrong mask')
            y,x=select(mask)
            if len(y)==0:raise ValueError('empty segment')
            q=a[y[:,None,None]+np.arange(11)[:,None],x[:,None,None]+np.arange(11)]
            if not (np.isfinite(q).all() and (q>=0).all()):raise ValueError('invalid sample')
            groups[split].append(q)
            print(split,site,len(q),flush=True)
            for r,c in zip(y,x):w.writerow([split,site,r+offset[0],c+offset[1]])
    for k,vals in groups.items():
        a=np.concatenate(vals,axis=0)
        print(k,a.shape)
        np.save(dest/(k+'.npy'),a)

if __name__ == '__main__':
    make(*map(Path,sys.argv[1:]))
