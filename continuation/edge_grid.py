import numpy as np
from pathlib import Path
import json
from scipy.ndimage import gaussian_filter1d
import itertools
def frame(K):
    pts=K[:,-1].astype(float)
    # one orthonormal basis for traversal across and beyond the known edge
    def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-6)
    trav=unit(gaussian_filter1d(pts-K[:,-min(10,K.shape[1])],3,axis=0).mean(0))
    down=unit(np.diff(pts,axis=0).mean(0))
    outward=unit(np.cross(trav,down))
    trav=unit(np.cross(down,outward))
    return trav,down,outward

def bounds(K,level):
    n=len(K)
    d,r,u=frame(K)
    v=K[:,-1]
    span=5.07*n
    ends=np.concatenate([v, v+d*span])
    if level==0:
        # The 8-cell pilot starts about 41 scan voxels behind the edge.
        ends=np.concatenate([ends,K[:,-9]])
    margin=50+0.12*span
    centers=np.stack([ends+u*margin,ends-u*margin],0).reshape(-1,3)
    lo=(centers.min(0)-25-8*2**level)[::-1]
    hi=(centers.max(0)+25+8*2**level)[::-1]
    return np.floor(lo/2**level).astype(int), np.ceil(hi/2**level).astype(int)
def cover(lo,hi):
    return list(itertools.product(*(range(a//128,b//128+1) for a,b in zip(lo,hi))))
