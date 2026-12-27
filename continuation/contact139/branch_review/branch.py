"""Predict from masked CT and the three displayed locations. No labels or comparator."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
import time
import numpy as np
from scipy.ndimage import gaussian_filter

from sections import PITCH, rows, frame

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'production/transfer/divergence/ct_route'))
from trace import walk

NAMES=('AndreasHad04','Abd Elilah')
OFFSETS=(-6,-3,0,3,6)

def predict(ct,points,length=300):
    if type(length) is not int or length < 300 or length > 900 or length % 2:
        raise ValueError("invalid frame length")
    if (ct.shape!=(25,length+1,161) or points.shape!=(3,2) or not np.isfinite(ct).all() or
        not np.isfinite(points).all() or not np.allclose(points[0],[24,80])):
        raise ValueError('expected a complete centred strip')
    # Both candidate marks define the section. Neither constrains where a walk ends.
    tracks=[]
    for sigma in [(1.8,.55,.55),(3.4,1.6,1.6)]:
        view=gaussian_filter(ct.astype('f'),sigma)
        for offset in OFFSETS:
            y=walk(view[12+offset,24:])
            x=np.arange(24,length+1,2)
            ok=(y>3)&(y<157)&(view[12+offset,x,y]>1)
            n=np.logical_and.accumulate(ok).sum()
            tracks.append(np.stack((x,y),1)[:n])
    marks=points[1:]
    dist=np.full((len(tracks),2),1.e4)
    for i,t in enumerate(tracks):
        if len(t) and t[-1,0]>=marks[:,0].max():
            dist[i]=np.linalg.norm(t[:,None]-marks,axis=2).min(0)*PITCH
    # Median relative preference. Downweight tracks that miss both.
    sa=dist.min(1)
    delta=dist[:,1]-dist[:,0]
    preference=np.median(np.clip(delta/60,-1,1)*np.clip((90-sa)/50,0,1))
    win=int(preference<0)
    votes=int(((dist[:,win]<=42.13)&(dist[:,1-win]-dist[:,win]>=14)).sum())
    strong=bool(abs(preference)>=.40 and votes>=7)
    # Use an actual central trace, never a path averaged across a gap.
    return dict(vote=NAMES[win] if preference else 'none',evidence=round(float(preference),6),
                votes=votes,strong=strong,trace=tracks[2].tolist())

def run(source,folder,out,custom=False):
    starts=time.perf_counter()
    res={}
    for key,pts in rows(source,not custom):
        with np.load(folder/(key+'.npz'),allow_pickle=False) as a:
            if not np.allclose(a['points'],frame(pts)[2]):
                raise ValueError('section geometry mismatch')
            ct=a['ct']
            res[key]=predict(ct,a['points'])
            res[key]['section_sha256']=sha256(ct.astype('<f4').tobytes()).hexdigest()
    if not custom and len(res)!=100:
        raise ValueError('incomplete')
    with out.open('x') as f:
        f.write(json.dumps(res,sort_keys=True,separators=(',',':'))+'\n')
    print(len(res),'strips, including local I/O',round(time.perf_counter()-starts,2),'seconds')
    print(sha256(out.read_bytes()).hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','folder','out'):
        p.add_argument(k,type=Path)
    p.add_argument('--custom',action='store_true')
    run(**vars(p.parse_args()))
