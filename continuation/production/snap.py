"""One bounded M7 normal update on a GrowPatch result. No hidden XYZ or labels."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy import ndimage as nd

from growpatch import CASE, SECOND

OFFSETS=np.arange(-5,5.01,.5)


def profile(q,sample):
    # q is a full rectangular surface, including the checked band at left.
    if (q.ndim!=3 or q.shape[2]!=3 or min(q.shape[:2])<4
            or not np.isfinite(q).all() or not (q>0).all()):
        raise ValueError('invalid patch')
    dy,dx=np.gradient(q.astype(float),axis=(0,1))
    normal=np.cross(dx,dy)
    length=np.linalg.norm(normal,axis=2)
    if (length<1e-6).any():
        raise ValueError('collapsed tangent frame')
    normal/=length[...,None]
    pts=q[:,:,None,:]+normal[:,:,None,:]*OFFSETS[:,None]
    a=sample(pts.reshape(-1,3)).reshape(pts.shape[:-1])
    if not (np.isfinite(a).all() and a.min()>=0 and a.max()<=1.000001):
        raise ValueError('invalid sample')
    return a,normal


def shift(a,known):
    # Take a single, well-contained run of M7 support. Contacts and clipped
    # profiles do not vote. A neighbor cannot make an abstaining vertex move.
    active=a>=.5
    count=(~active[...,:-1]&active[...,1:]).sum(axis=2)
    good=(count==1)&~active[...,0]&~active[...,-1]&(active.sum(2)>=2)
    mass=a*active
    center=(mass@OFFSETS)/np.maximum(mass.sum(2),1e-12)
    good &= abs(center)<=4.
    votes=good[:,:known]
    if votes.sum()<100:
        raise ValueError('too few votes for bias calibration')
    bias=np.median(center[:,:known][votes])
    weight=nd.gaussian_filter(good.astype(float),1.0)
    u=nd.gaussian_filter(good*(center-bias),1.0)/np.maximum(weight,1e-10)
    delta=np.where(good & (weight>=.35),np.clip(u,-1.999,1.999),0.)
    delta[:,:known]=0.
    return delta,float(bias)


def snap(q,known,sample):
    if not 0<known<q.shape[1]:
        raise ValueError('unknown band width')
    a,n=profile(q,sample)
    delta,bias=shift(a,known)
    out=(q+delta[...,None]*n).astype('<f4')
    if (not np.array_equal(out[:,:known],q[:,:known]) or
            np.linalg.norm(out.astype(float)-q,axis=2).max()>2):
        raise ValueError('moved seed or exceeded the update budget')
    return out,bias


def samples(folder,xyz,used):
    """Trilinear interpolation from local M7 L0 chunks. No implicit missing fill."""
    import numcodecs
    meta=json.loads((folder/'.zarray').read_bytes())
    if (meta['shape']!=[20974,6621,6621] or meta['chunks']!=[192]*3
            or meta['dtype']!='|u1' or meta['order']!='C' or meta['fill_value']!=0
            or meta['compressor']['id']!='blosc' or meta['dimension_separator']!='/'):
        raise ValueError('wrong M7 level')
    zyx=xyz[:,::-1]
    if not ((zyx>=0)&(zyx<np.array(meta['shape'])-1)).all():
        raise ValueError('outside prediction volume')
    # Read only tiles containing an interpolation corner. Group and reuse all
    # points in a tile, including fractional points across tile boundaries.
    result=np.zeros(len(zyx))
    index=np.floor(zyx).astype(np.int32)
    frac=zyx-index
    from functools import lru_cache

    @lru_cache(32)
    def tile(key):
        f=folder/key
        raw=f.read_bytes()
        used[key]=hashlib.sha256(raw).hexdigest()
        return np.frombuffer(numcodecs.Blosc().decode(raw),dtype=np.uint8).reshape((192,)*3)

    cell=index//192
    # Cache one block at a time, with at most seven neighbor faces.
    keys=cell[:,0]*10000+cell[:,1]*100+cell[:,2]
    order=np.argsort(keys,kind='stable')
    for group in np.split(order,np.flatnonzero(np.diff(keys[order]))+1):
        lower=index[group]
        w=frac[group]
        v=np.zeros(len(group))
        for off in np.ndindex(2,2,2):
            corner=lower+off
            tag=(corner[:,0]//192)*10000+(corner[:,1]//192)*100+corner[:,2]//192
            weights=np.where(off,w,1-w).prod(1)
            for t in np.unique(tag):
                take=(tag==t)&(weights>0)
                if not take.any():
                    continue
                block=tile(f'{t//10000}/{(t//100)%100}/{t%100}')
                v[take]+=weights[take]*block[tuple((corner[take]%192).T)]
        result[group]=v/255.
    tile.cache_clear()
    return result


def main():
    p=ArgumentParser(description=__doc__)
    for k in ('gp','m7level','output'):
        p.add_argument(k,type=Path)
    p.add_argument('--second',action='store_true')
    p.add_argument('--smooth',action='store_true')
    a=p.parse_args()
    name=SECOND if a.second else CASE
    mode=snap
    if a.smooth:
        from coherent import coherent
        mode=coherent
    with np.load(a.gp/(name+'.npz'),allow_pickle=False) as f:
        q,v=f['Q'],f['VQ']
    want=np.zeros((424,424),bool)
    want[52:372,12:372]=True
    if q.shape!=(424,424,3) or q.dtype!=np.dtype('<f4') or not np.array_equal(v,want):
        raise ValueError('wrong registered prediction')
    used={}
    out,bias=mode(q[v].reshape(320,360,3),40,lambda xyz:samples(a.m7level,xyz,used))
    change=np.linalg.norm(out.astype(float)-q[v].reshape(out.shape),axis=2)
    q[v]=out.reshape(-1,3)
    a.output.mkdir()
    np.savez_compressed(a.output/(name+'.npz'),Q=q,VQ=v)
    (a.output/'inputs.json').write_text(json.dumps(used,sort_keys=True,indent=2)+'\n')
    print('bias',bias,'moved',int((change>0).sum()),'max',change.max(),
          'input chunks',len(used),'xyz',hashlib.sha256(q[v].tobytes()).hexdigest())


if __name__=='__main__':
    main()
