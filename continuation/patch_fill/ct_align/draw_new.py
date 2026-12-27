"""Draw spatially separated tiles and separate withheld coordinates from inference."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
from refine import HERE, ct, INSIDE, INNER
from read_gp import load, SITES
from read1667 import read

SCROLLS=['paris','1667']
OLD={'paris':['train','paris'],'1667':['interior']}
EXAMPLES={'paris':[378,933,1022,1451,1473,2694,758,1007,1261],
          '1667':[1728,2740,3682,5308,5629,6362,2493,160,1405]}
N=48


def hashfile(path):
    return sha256(path.read_bytes()).hexdigest()


def order(value):
    return sha256(('ridge-ct-20261227-v1|'+value).encode()).hexdigest()


def available(work,tiles,sc):
    for line in (HERE.parent/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split()
        if name.split('/')[0]==SITES[3] and hashfile(work/'meshgp'/name)!=digest:
            raise ValueError('changed GP input')
    if sc=='paris':
        xyz=load(SITES[3],work/'meshgp')
        valid=np.isfinite(xyz).all(-1)
        offset=(0,0)
    else:
        xyz,valid=read(work/'mesh1667',np.s_[128:500,4500:6000])
        offset=(128,4500)
    pitch=ct.PITCH_UM[sc]
    lock=json.loads((HERE.parent/'lock.json').read_text())
    prev=[]
    for key in OLD[sc]:
        path=tiles/(key+'.npy')
        if hashfile(path)!=lock[path.name]:
            raise ValueError('old sample digest mismatch')
        prev.append(np.load(path,allow_pickle=False))
    used=cKDTree(np.concatenate(prev).reshape(-1,3))
    context=prev[-1][EXAMPLES[sc],5,5].astype(float)
    far=np.zeros_like(valid)
    dist=used.query(xyz[valid],distance_upper_bound=1001/pitch,workers=3)[0]
    far[valid]=dist*pitch>1000
    origins=[(i,j) for i in range(0,len(xyz)-10,11) for j in range(0,xyz.shape[1]-10,11)
             if far[i:i+11,j:j+11].all()]
    candidates=sorted(origins,key=lambda p:order(f'{sc}/{p[0]}/{p[1]}'))
    picked=[]
    for i,j in candidates:
        patch=xyz[i:i+11,j:j+11].copy()
        pos=patch[INNER].astype(float).mean(0)
        if np.linalg.norm(context-pos,axis=1).min()*pitch<=5000:
            continue
        if any(np.linalg.norm(v-pos)*pitch<=2700 for v in picked):
            continue
        picked.append(pos)
        yield i+offset[0],j+offset[1],patch
        if len(picked)==N:
            return
    raise ValueError('insufficient spatially separated sites')


def draw(work,tiles,out):
    rows=[]
    refs=[]
    for sc in SCROLLS:
        for i,j,tile in available(work,tiles,sc):
            refs.append(tile)
            rows.append([len(rows),sc,i,j])
    out.mkdir(parents=True,exist_ok=False)
    with (out/'locations.csv').open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['id','scroll','row','col'])
        w.writerows(rows)
    a=np.stack(refs)
    np.save(out/'reference.npy',a)
    a[:,INSIDE]=-1
    np.save(out/'masked.npy',a)
    print('tiles',len(rows),'per scroll',N)


if __name__=='__main__':
    draw(*map(Path,sys.argv[1:]))
