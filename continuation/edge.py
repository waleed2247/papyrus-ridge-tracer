"""Exploratory CPU surface extension on oblique 9.362 µm CT patches, from approved XYZ only."""
import argparse
from pathlib import Path
import hashlib
import json

import numpy as np
from scipy import ndimage as ndi
from edge_grid import frame, bounds, cover

CELL = 47.46 / 9.362
MODES = ("narrow_regression","narrow_principal","wide_regression","wide_principal")


def power(n):
    return 1 if n <= 80 else 2


def approved(path):
    with np.load(path/"arrays.npz",allow_pickle=False) as src:
        k,s = src["K"],src["S"]
        known = np.asarray(src["P"][k],float)
    if k.dtype!=bool or s.dtype!=bool or not np.isfinite(known).all() or (k&s).any():
        raise ValueError("invalid masks")
    i,j = np.where(k)
    a,b = np.where(s)
    n,w = int(np.ptp(i)+1),int(np.ptp(j)+1)
    if (w<16 or n*w!=k.sum() or n*n!=s.sum() or np.ptp(a)+1!=n or np.ptp(b)+1!=n
            or a.min()!=i.min() or b.min()!=j.max()+1 or n not in (40,80,160,320)):
        raise ValueError("requires a square extension to the right of a full band")
    return known.reshape(n,w,3),k,s


def volume(cache,band,pins=None,level=None):
    if level is None:
        level = power(len(band))
    lo,hi = bounds(band,level)
    out = np.empty(tuple(hi-lo+1),np.uint8)
    for pos in cover(lo,hi):
        name = "_".join(map(str,(level,*pos)))
        f = cache/name
        if f.stat().st_size!=128**3:
            raise ValueError("wrong chunk size")
        data = np.memmap(f,mode="r",dtype="u1",shape=(128,)*3)
        if pins is not None and hashlib.sha256(data).hexdigest()!=pins[name]:
            raise ValueError("wrong CT bytes")
        loc = np.array(pos)*128
        a,b = np.maximum(lo,loc),np.minimum(hi+1,loc+128)
        out[tuple(map(slice,a-lo,b-lo))] = data[tuple(map(slice,a-loc,b-loc))]
    return out,lo,2**level


def tensors(ct,forward,normal,scale=1):
    # Project voxel gradients into the plane perpendicular to the mean row.
    # Pool products on a half-rate grid with the same origin for each channel.
    f = np.zeros(ct.shape,np.float32)
    g = np.zeros_like(f)
    for j,direction in enumerate(np.eye(3,dtype=int)):
        derivative = ndi.gaussian_filter(ct, .8*scale, order=direction, output=np.float32)
        if scale!=1:
            derivative *= scale
        f += forward[2-j]*derivative
        g += normal[2-j]*derivative
        del derivative
    def reduce(a):
        ndi.gaussian_filter(a,1.*scale,output=a)
        return a[::2,::2,::2].copy()
    xx = reduce(f*f)
    xy = reduce(f*g)
    yy = reduce(g*g)
    del f,g
    return [[ndi.gaussian_filter(m,r*scale) for m in (xx,xy,yy)] for r in (.9,2.2)]


def march(band, length, fields, floor, factor, forward, normal, matched=False):
    # Each row tracks an advancing point in an oblique plane. The transverse
    # displacement in the third direction is inherited from the approved edge.
    rows = len(band)
    p = np.tile(band[:,-1],(4,1,1))
    init = ndi.gaussian_filter1d(band[:,-1]-band[:,-8],1.5,axis=0)
    angle = np.tile(np.arctan2(init@normal,init@forward),(4,1))
    shape = np.array(fields[0][0].shape)
    alive = np.ones((4,rows),bool)
    steps = 3 if factor==2 or matched else 2
    output = np.empty((4,rows,length,3),dtype=np.float32)
    valid = np.empty((4,rows,length),bool)
    for t in range(length):
        for _ in range(steps):
            xyz = ((p[:,:,::-1]-(factor-1)/2)/factor-floor)/2
            alive &= ((xyz>=1)&(xyz<shape-2)).all(axis=-1)
            target = np.empty_like(angle)
            for i,field in enumerate(fields):
                sl = slice(2*i,2*i+2)
                loc = np.moveaxis(xyz[sl],-1,0)
                ff,fg,gg = [ndi.map_coordinates(m,loc,order=1,mode="nearest") for m in field]
                target[2*i] = np.arctan2(-fg[0],gg[0]+1.)
                target[2*i+1] = .5*np.arctan2(-2*fg[1],gg[1]+1.-ff[1])
            change = (target-angle+np.pi/2)%np.pi-np.pi/2
            angle += .65*np.clip(change,-.35,.35)
            angle = ndi.gaussian_filter1d(angle,.65,axis=1,mode="nearest")
            trial = p+(CELL/steps)*(np.cos(angle)[:,:,None]*forward+np.sin(angle)[:,:,None]*normal)
            # Mild transverse relaxation, applied only along the local normal.
            direction = -np.sin(angle)[:,:,None]*forward+np.cos(angle)[:,:,None]*normal
            gap = ndi.gaussian_filter1d(trial,.7,axis=1,mode="nearest")-trial
            p = trial+.20*direction*np.sum(direction*gap,axis=2,keepdims=True)
        output[:,:,t]=p
        valid[:,:,t]=alive
    return output,valid


def solve(band,ct,floor,factor,matched=False):
    forward,_,normal = frame(band)
    fields = tensors(ct,forward,normal,2 if matched else 1)
    pilot,ok = march(band[:,:-8],8,fields,floor,factor,forward,normal,matched)
    error = np.linalg.norm(pilot[:,:,-1]-band[None,:,-1],axis=-1).mean(axis=1)
    error[~ok.all(axis=(1,2))]=np.inf
    if not np.isfinite(error).all():
        raise ValueError("seed outside CT")
    result,valid = march(band,len(band),fields,floor,factor,forward,normal,matched)
    chosen = int(np.argmin(error))
    return result[chosen],valid[chosen],chosen,error


def run(path,cache,out,pins=None,level=None,matched=False):
    band,k,s = approved(path)
    ct,lo,factor = volume(cache,band,pins,level)
    surface,valid,index,errors = solve(band,ct,lo,factor,matched)
    Q = np.full((*k.shape,3),-1.,np.float32)
    VQ = k.copy()
    Q[k] = band.reshape(-1,3)
    Q[s] = surface.reshape(-1,3)
    VQ[s] = valid.ravel()
    Q[~VQ]=-1.
    with (out/(path.name+".npz")).open("xb") as f:
        np.savez_compressed(f,Q=Q,VQ=VQ,mode=MODES[index],pilot=errors)
    print(path.name,MODES[index],valid.mean().round(3),errors.round(2),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("cases","cache","out"):
        p.add_argument(key,type=Path)
    p.add_argument("names",nargs="*")
    p.add_argument("--pins",type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    pins=json.loads(a.pins.read_text()) if a.pins else None
    for name in a.names or sorted(path.name for path in a.cases.glob("*_extend_*")):
        run(a.cases/name,a.cache,a.out,pins)
