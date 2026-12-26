"""Replay the registered distance endpoint on locked meshes without private files.

Independent implementation of AndreasHad's sampling convention for intact disks.
An interior hole, missing early coverage or a changed mesh fails this check.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import median,mean
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from evaluate import verify
from guide import grid


def distance(q, path):
    # Resample all three coordinates at once. The original scorer requires
    # finite central differences in both grid directions at each sample.
    # Match the fixed-point interpolation table (32 subdivisions). Use
    # explicit weights so public replay has no OpenCV dependency.
    u = np.rint(np.arange(601)*32/5).astype(int)
    i = u//32
    v = ((u%32)/32).astype('f')
    a = np.pad(np.where(q>0,q,np.nan).astype('f'),((0,1),(0,1),(0,0)),constant_values=np.nan)
    dense = np.zeros((601,601,3),'f')
    for dy,wy in enumerate((1-v,v)):
        for dx,wx in enumerate((1-v,v)):
            dense += a[i[:,None]+dy, i[None,:]+dx]*(wy[:,None]*wx[None,:])[...,None]
    mask = ndi.binary_erosion(np.isfinite(dense).all(2))
    if not np.array_equal(ndi.binary_fill_holes(mask),mask):
        raise ValueError('Hole in the interpolated patch')
    interior = ndi.binary_erosion(mask, structure=np.ones((3,3),bool))
    tree = cKDTree(dense[mask])
    s = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    u = np.arange(0.,s[-1])
    walk = np.column_stack([np.interp(u,s,x) for x in path.T])
    dist, idx = tree.query(walk)
    if dist[0]>1:
        raise ValueError('Bad seed')
    for j, (error, inside) in enumerate(zip(dist,interior[mask][idx])):
        if not inside and error>1:
            return max(j-1,0),'edge'
        if error>4.5:
            return j,'over'
    return len(u)-1,'walk_end'


def replay(sample, patches, traces, dest, guided=None):
    here=Path(__file__).parent
    meta=json.loads((here/f'{sample}.json').read_text())
    keys='predictions.json' if sample=='draw' else 'second_predictions.json'
    if verify(patches,20)!=json.loads((here/keys).read_text()):
        raise ValueError('Paired prediction lock differs')
    if (patches/'starts.sha256').read_text()!=meta['starts']:
        raise ValueError('Start set mismatch')
    with np.load(traces,allow_pickle=False) as z:
        paths=[z[str(i)] for i in range(1,21)]
    if sha256(b''.join(v.astype('<f8').tobytes() for v in paths)).hexdigest()!=meta['ordered_paths']:
        raise ValueError('Different walks')
    arms={'base':patches/'base','recovered':patches/'recovered'}
    if guided is not None:
        if sample!='second':
            raise ValueError('The guide trial uses the second sample')
        arms['guided']=guided
        expected=json.loads((here/'guide_lock.json').read_text())
    rows=[]
    for i,path in enumerate(paths,1):
        row=dict(nr=i)
        for name,folder in arms.items():
            a=grid(folder/f'{i:02d}.tifxyz')
            if name=='guided' and sha256(a.tobytes()).hexdigest()!=expected[i-1]['xyz']:
                raise ValueError('Guided patch changed')
            j,why=distance(a,path)
            mm=round(j*.009362,6)
            row[name+'_mm']=mm
            row[name+'_event']=why
            row[name+'_2mm']=int(mm>=2)
        rows.append(row)
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for name in arms:
        vals=[r[name+'_mm'] for r in rows]
        change=[r[name+'_2mm']-r['base_2mm'] for r in rows]
        print(name,'passes',sum(x>=2 for x in vals),'gained',change.count(1),
              'lost',change.count(-1),'median',median(vals),'mean capped',mean(min(2,x) for x in vals))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('sample',choices=('draw','second'))
    for k in ('patches','traces','dest'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--guided',type=Path)
    replay(**vars(cli.parse_args()))
