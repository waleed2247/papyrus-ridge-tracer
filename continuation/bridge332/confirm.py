"""Second fixed simulation. Use CT on longer intervals and geometric edits locally."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

from acquire import sources
from bench import arc,at,error
from guides import geometry,route,chain,HALF
import volume

def hybrid(points,cache):
    anchors=np.asarray(points,float)
    if anchors.ndim!=2 or anchors.shape[1]!=3 or len(anchors)<2 or not np.isfinite(anchors).all():
        raise ValueError('expected at least two XYZ anchors')
    if np.min(anchors)<=0 or np.any(anchors>=np.array([15761,15761,33592])):
        raise ValueError('outside native volume')
    out=[]
    for pair in zip(anchors,anchors[1:]):
        d=np.linalg.norm(pair[1]-pair[0])
        if d==0:
            raise ValueError('coincident anchors')
        if d<=135:
            out.append(np.linspace(*pair,max(1,round(d/8))+1)[:-1])
        else:
            out.append(chain(pair,cache)[:-1])
    return np.vstack([*out,anchors[-1]])

def jobs(folder):
    for j,(path,digest) in enumerate(sources(folder),1):
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError('annotation mismatch')
        p=np.array([v['position'] if isinstance(v,dict) else v for v in json.loads(raw)['line_points']],float)
        d=arc(p)
        for letter,offset in [('F',-5004),('G',5004)]:
            s=d[-1]/2+offset+np.linspace(-500,500,33)
            if s[0]<0 or s[-1]>d[-1]:
                raise ValueError('short path')
            yield f'L{j:02}{letter}',p,d,s,at(p,d,s)

def evaluate(job,cache,pins):
    key,p,d,s,a=job
    row=dict(site=key)
    memo={}
    def split(m,i,j):
        pair=a[[i,j]]
        ct=m=='guided' or (m=='hybrid' and np.linalg.norm(pair[1]-pair[0])>135)
        tag=i,j,ct
        if tag not in memo:
            ref=np.vstack((pair[0],p[(d>s[i])&(d<s[j])],pair[1]))
            pred=pair
            if ct:
                try:
                    b,v,xyz=geometry(pair)
                except ValueError:
                    pred=None
                else:
                    needed=[k for k in volume.keys(xyz) if volume.name(k) not in pins]
                    if needed:
                        pins.update(volume.preload(cache,needed))
                    view=gaussian_filter1d(volume.sample(cache,xyz,pins),1.25,axis=0)[4]
                    y=route(view)
                    if (np.median(np.ptp(view,axis=1))<2 or np.min(view[::2][np.arange(len(y)),y])<=1
                        or y.min()<2 or y.max()>2*HALF-2):
                        pred=None
                    else:
                        pred=b[::2]+4*(y-HALF)[:,None]*v
            memo[tag]=pred is not None and error(ref,pred)[0]<=38
        if memo[tag]:
            return 0,0
        if j-i==1:
            return 0,1
        h=(i+j)//2
        l,x=split(m,i,h)
        r,y=split(m,h,j)
        return 1+l+r,x+y
    for m in ('chord','guided','hybrid'):
        counts=np.array([split(m,i,i+8) for i in range(0,32,8)])
        row[m+'_extra'],row[m+'_unresolved']=counts.sum(axis=0)
        row[m+'_start']=int(np.sum(counts[:,0]==0))
    return row

def test(folder,cache,target):
    tasks=list(jobs(folder))
    work=set()
    for k,p,d,s,a in tasks:
        for i in range(0,32,8):
            try:
                xyz=geometry(a[[i,i+8]])[2]
            except ValueError:
                continue
            work.update(volume.keys(xyz))
    pins=volume.preload(cache,work)
    rows=[]
    for task in tasks:
        rows.append(evaluate(task,cache,pins))
        if len(rows)%20==0:
            print(len(rows),'windows',flush=True)
    with target.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print({k:int(sum(r[k] for r in rows)) for k in rows[0] if k!='site'})
    print('pin hash',sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest())

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['test','trace'])
    for k in ('source','cache','output'):
        cli.add_argument(k,type=Path)
    a=cli.parse_args()
    if a.mode=='test':
        test(a.source,a.cache,a.output)
    else:
        with a.source.open() as f:
            if f.readline().strip()!='x,y,z':
                raise ValueError('expected x,y,z header')
            q=hybrid(np.loadtxt(f,delimiter=','),a.cache)
        with a.output.open('x') as f:
            np.savetxt(f,q,delimiter=',',fmt='%.8f',header='x,y,z',comments='')
