"""CT interpolation between user anchors. Keep the guide as the gap gets short."""
import argparse
from pathlib import Path
import json

import numpy as np
from scipy.ndimage import gaussian_filter1d

from bridge import costs, STEPS, UM, HALF
import volume

def geometry(pair):
    p=np.asarray(pair,float)
    if p.shape!=(2,3) or not np.isfinite(p).all():
        raise ValueError('expected two XYZ positions')
    d=p[1]-p[0]
    span=np.linalg.norm(d)
    if not 16<=span<=1100 or abs(d[2])>.5*span:
        raise ValueError('expected a near-axial interval of 16 to 1100 native voxels')
    v=np.cross([0,0,1],d)
    v/=np.linalg.norm(v)
    w=np.cross(d/span,v)
    b=np.linspace(*p,2*round(span/8)+1)
    y=np.arange(-HALF,HALF+1)
    z=np.arange(-4,5)
    return b,v,b[None,:,None]+4*y[None,None,:,None]*v+4*z[:,None,None,None]*w

def route(view):
    # Anchored Viterbi with a soft preference for the chord on short sections.
    n,width=view.shape
    cost=costs(view)
    depth=np.arange(width)-width//2
    radius=max(1.2, (n-1)*.095)
    prior=.22*(depth/radius)**2
    y=np.arange(width)[:,None]
    j=y+STEPS
    bad=(j<0)|(j>=width)
    j=np.clip(j,0,width-1)
    k=np.arange(len(STEPS))
    a=cost[1::2,(j+y)//2,k]+cost[1::2,(j+y+1)//2,k]
    c=.25*(a+2*cost[2::2,j,k])+prior[j]
    c[:,bad]=np.inf
    pen=.27*(STEPS[:,None]-STEPS[None,:])**2
    val=np.full((width,len(STEPS)),np.inf)
    val[width//2]=0
    picks=[]
    for col in c[::-1]:
        q=(val[j,k]+col)[:,None,:]+pen
        picks.append(q.argmin(2))
        val=q.min(2)
    path=[width//2]
    prev=val[path[0]].argmin()
    for pick in reversed(picks):
        prev=pick[path[-1],prev]
        path.append(path[-1]+STEPS[prev])
    assert path[-1]==width//2
    return np.asarray(path)

def interpolate(pair,cache,pins):
    b,v,xyz=geometry(pair)
    ct=volume.sample(cache,xyz,pins)
    view=gaussian_filter1d(ct,1.25,axis=0)[4]
    y=route(view)
    if (np.median(np.ptp(view,axis=1))<2 or np.min(view[::2][np.arange(len(y)),y])<=1
        or y.min()<2 or y.max()>2*HALF-2):
        raise ValueError('insufficient CT support')
    return b[::2]+4*(y-HALF)[:,None]*v

def chain(points,cache):
    pts=np.asarray(points,float)
    if pts.ndim!=2 or pts.shape[1]!=3 or len(pts)<2:
        raise ValueError('pass at least two native XYZ anchors')
    pairs=list(zip(pts,pts[1:]))
    pins=volume.preload(cache,[k for p in pairs for k in volume.keys(geometry(p)[2])])
    paths=[]
    for p in pairs:
        q=interpolate(p,cache,pins)
        paths.extend(q[:-1])
    return np.vstack([*paths,pts[-1]])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    parser.add_argument('input',type=Path,help='CSV with x,y,z header in native scan voxels')
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with args.input.open() as f:
        if f.readline().strip()!='x,y,z':
            raise ValueError('require x,y,z header')
        result=chain(np.loadtxt(f,delimiter=','),args.cache)
    with args.output.open('x') as f:
        np.savetxt(f,result,delimiter=',',header='x,y,z',comments='',fmt='%.8f')
