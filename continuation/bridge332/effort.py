"""Oracle correction budget on distinct positions of the same public slice lines."""
import csv
import sys
import json
from pathlib import Path
from hashlib import sha256

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from bench import arc,at,solve,error,densify
from acquire import sources
from guides import geometry,route,HALF
import volume

METHODS=('chord','brightness','unregularized','guided')

def intervals(folder):
    for j,(path,digest) in enumerate(sources(folder),1):
        data=path.read_bytes()
        if sha256(data).hexdigest()!=digest:
            raise ValueError('changed annotation')
        p=np.array([v['position'] if isinstance(v,dict) else v for v in json.loads(data)['line_points']],float)
        dist=arc(p)
        for letter,offset in [('D',-3336),('E',3336)]:
            centre=dist[-1]/2+offset
            if centre-500<0 or centre+500>dist[-1]:
                raise ValueError('line too short')
            # Store a canonical array of sampled positions plus the actual knots.
            s=centre-500+np.arange(33)*(1000/32)
            yield f'L{j:02}{letter}',p,dist,s,at(p,dist,s)

def setup(folder,cache):
    keys=set()
    # Cache for the widest corridors. Inner cases may need more chunks.
    for k,p,d,s,a in intervals(folder):
        for i in range(0,32,8):
            try:
                coords=geometry(a[[i,i+8]])[2]
            except ValueError:
                continue
            keys.update(volume.keys(coords))
    return volume.preload(cache,keys,12)

def evaluate(p,d,s,a,cache,pins):
    memo={}
    def test(i,j):
        if (i,j) in memo:
            return memo[i,j]
        pair=a[[i,j]]
        truth=np.vstack((pair[0],p[(d>s[i])&(d<s[j])],pair[1]))
        hits={m:False for m in METHODS}
        hits['chord']=bool(error(truth,pair)[0]<=38)
        try:
            b,v,xyz=geometry(pair)
        except ValueError:
            memo[i,j]=hits
            return hits
        need=[k for k in volume.keys(xyz) if volume.name(k) not in pins]
        if need:
            pins.update(volume.preload(cache,need))
        view=gaussian_filter1d(volume.sample(cache,xyz,pins),1.25,axis=0)[4]
        if np.median(np.ptp(view,axis=1))>=2:
            for method,y in zip(METHODS[1:],(solve(view,False),solve(view),route(view))):
                support=np.min(view[::2][np.arange(len(y)),y])>1 and y.min()>=2 and y.max()<=2*HALF-2
                pred=b[::2]+4*(y-HALF)[:,None]*v
                hits[method]=bool(support and error(truth,pred)[0]<=38)
        memo[i,j]=hits
        return hits

    def solve_segment(m,i,j):
        if test(i,j)[m]:
            return 0,0
        if j-i==1:
            return 0,1
        mid=(i+j)//2
        l,miss1=solve_segment(m,i,mid)
        r,miss2=solve_segment(m,mid,j)
        return 1+l+r,miss1+miss2

    row={}
    for m in METHODS:
        counts=np.sum([solve_segment(m,i,i+8) for i in range(0,32,8)],axis=0)
        row[m+'_extra']=int(counts[0])
        row[m+'_unresolved']=int(counts[1])
        row[m+'_start']=sum(int(test(i,i+8)[m]) for i in range(0,32,8))
    return row

def run(folder,cache,out):
    pins=setup(folder,cache)
    print('cached chunks',len(pins),flush=True)
    rows=[]
    for key,p,d,s,a in intervals(folder):
        rows.append(dict(site=key,**evaluate(p,d,s,a,cache,pins)))
        if len(rows)%10==0:
            print(len(rows),'windows',flush=True)
    with out.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print({k:sum(r[k] for r in rows) for k in rows[0] if k!='site'})
    print('chunk digest',sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest())

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
