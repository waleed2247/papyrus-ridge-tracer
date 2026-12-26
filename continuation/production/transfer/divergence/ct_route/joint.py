"""Development follow-up. Joint CT and M7 on the original PHerc. 1451 twenty only."""
from pathlib import Path
import argparse
import json
from hashlib import sha256
import numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d

from catalog import catalog,start
from experiment import sha
from surface_data import load
from trace import costs,STEPS,HALF,SPAN,DEPTH,CENTER,axes
from slabs import slab


def route(c):
    """Short-horizon curvature-regularized path. Same transitions as the CT trial."""
    w=c.shape[1]
    j=np.arange(w)[:,None]
    dst=j+STEPS
    valid=(0<=dst)&(dst<w)
    dst=np.clip(dst,0,w-1)
    k=np.arange(len(STEPS))
    lo,hi=(j+dst)//2,(j+dst+1)//2
    penalty=(.20*(STEPS[:,None]-STEPS[None,:])**2).astype(np.float32)
    step=(c[1::2,lo,k]+c[1::2,hi,k]+2*c[2::2,dst,k])*.25
    step[:,~valid]=np.inf
    path=[w//2]
    prev=3
    for first in range(0,len(step),6):
        v=np.zeros((w,len(STEPS)),np.float32)
        choices=[]
        for at in range(min(first+18,len(step))-1,first-1,-1):
            a=step[at]+v[dst,k]
            f=a[:,None,:]+penalty
            v=f.min(2)
            if at<first+6:
                choices.append(f.argmin(2))
        for d in reversed(choices):
            prev=d[path[-1],prev]
            path.append(int(path[-1]+STEPS[prev]))
    return np.array(path)


def joint(block,m7,p,b):
    if (m7.shape!=block.shape or block.shape!=(17,385,257)
            or not np.isfinite(block).all() or not np.isfinite(m7).all()
            or m7.min()<0 or m7.max()>1):
        raise ValueError('invalid inputs')
    ct=gaussian_filter1d(block.astype(float),1.,axis=0)[DEPTH+CENTER]
    m=gaussian_filter(m7.astype(float),(.8,.65,.65))[DEPTH+CENTER]
    # Tilt a small plane through each location. The center receives double weight.
    tilts=np.arange(-3,4)*.5
    v=np.arange(m.shape[2])
    best=np.full(m.shape[1:],-np.inf)
    tilt=np.zeros_like(best)
    for h in tilts:
        response=m[2].copy()
        for j,z in enumerate(CENTER):
            response+=m[j][:,np.clip(v+int(z*h),0,len(v)-1)]
        response=gaussian_filter(response/6,(1.,.4))-.025*h*h
        use=response>best
        best[use]=response[use]
        tilt[use]=h
    signal=np.clip(best,0,1)
    a,d=np.gradient(signal)
    aa,ad,dd=[gaussian_filter(x,2.)[...,None] for x in (a*a,a*d,d*d)]
    slope=STEPS/2
    loss=(aa+2*ad*slope+dd*slope**2)/((aa+dd+.0007)*(1+slope**2))
    energy=.55*costs(ct[2])+1.35*loss+1.80*(1-signal[...,None])**2
    center=route(energy.astype('f4'))
    x=np.arange(0,SPAN+1,2)
    h=gaussian_filter1d(tilt[x,center],2.)
    y=center[None,:]+CENTER[:,None]*h[None,:]
    path=np.zeros((len(CENTER),len(x),3))
    path[...,:2]=np.stack([np.broadcast_to(x,y.shape),y-HALF],axis=-1)@axes(b)
    path[...,2]=CENTER[:,None]
    q=path*4+p
    good=(np.abs(y-HALF)<HALF-3)
    ix=np.clip(np.rint(y).astype(int),0,m.shape[-1]-1)
    good &= ct[np.arange(len(CENTER))[:,None],x,ix]>1
    if not good[2,0]:
        raise ValueError('missing seed')
    q[:,~np.logical_and.accumulate(good.all(0))]=-1
    return q.astype('<f4')


def run(file,ct,level,out):
    out.mkdir()
    c=(ct/'pins.json').read_bytes()
    m=(level/'support.json').read_bytes()
    table=dict(ct=sha256(c).hexdigest(),m7=sha256(m).hexdigest(),paths={})
    g=catalog(file,'1451')
    for i in range(1,21):
        p,b=start(g[i])
        cube=slab(ct,json.loads(c),'1451',p,b)
        q=joint(cube,load(level,json.loads(m),p,b),p,b)
        if not np.array_equal(q[2,0],p):
            raise ValueError('moved seed')
        key=f'1451-{i}'
        table['paths'][key]=sha(q)
        np.save(out/(key+'.npy'),q)
        print(key,flush=True)
    (out/'lock.json').write_text(json.dumps(table,indent=1,sort_keys=True)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('file','ct','level','out'):
        parser.add_argument(arg,type=Path)
    run(**vars(parser.parse_args()))
