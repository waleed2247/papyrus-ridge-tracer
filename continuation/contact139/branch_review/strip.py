"""Export new CT strips, never silently revise an existing surface."""
import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates

from branch import NAMES
from sections import PITCH, frame, rows, sample
from lock import verify

SCAN='20260102150214'

def xyz(points):
    return (points[:,::-1]*2+.5).round(5)

def review(path,groups):
    result={}
    with path.open(newline='',encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            key=r['place']
            if key in result or key not in groups or r['volume']!=SCAN:
                raise ValueError('duplicate or unknown site or wrong scan')
            anchors=xyz(groups[key])
            listed=np.array([[float(r[p+k]) for k in 'xyz'] for p in ('seed_','voluta_','spiral_')])
            if not np.allclose(anchors,listed,rtol=0,atol=.0001):
                raise ValueError('wrong frame or marks')
            pick=r['review']
            if pick in ('A','B'):
                index='AB'.index(pick)
                if not np.allclose(anchors[index+1],[float(r[k]) for k in 'xyz'],rtol=0,atol=.0001):
                    raise ValueError('selection and coordinates disagree')
                result[key]=NAMES[index]
            elif pick in ('Pending','Uncertain'):
                if any(r[k] for k in 'xyz'):
                    raise ValueError('unexpected choice coordinates')
                result[key]=None
            else:
                raise ValueError('unknown decision')
    if not result:
        raise ValueError('empty review')
    return result

def candidate(ct,points,fit,choice):
    if choice is None:
        return None,'no selection'
    if not fit['strong'] or fit['vote']!=choice:
        return None,'unsupported selection'
    origin,basis,v=frame(points)
    mark=NAMES.index(choice)
    line=np.asarray(fit['trace'],dtype=float)
    if len(line)<2 or line[-1,0]<v[1:,0].max():
        return None,'early stop'
    if not (np.array_equal(line[0],[24.,80.]) and np.all(np.diff(line[:,0])==2)):
        raise ValueError('different seed or stride')
    d=np.linalg.norm(line[:,None]-v[None,1:],axis=-1).min(0)*PITCH
    if d[mark]>42.13 or d[1-mark]-d[mark]<14:
        return None,'central path inconclusive'
    # Stop at the nearest longitudinal sample to the selected mark.
    central=line[:np.argmin(abs(line[:,0]-v[1+mark,0]))+1]
    if len(central)<8:
        return None,'too short'
    if np.linalg.norm(central[-1]-v[1+mark])*PITCH>42.13:
        return None,'end beyond tolerance'
    x,y=central.T
    # Transport the centreline laterally by local brightness constancy.
    # dy/dz = -E(I_y I_z) / E(I_y^2), with damping and bounded steps.
    zgrad,_,ygrad=np.gradient(gaussian_filter(ct.astype('f'),1.1))
    smooth=lambda u:gaussian_filter(u,(1.,3.,2.))
    slope=-smooth(ygrad*zgrad)/(smooth(ygrad*ygrad)+.5)
    h=np.empty((9,len(x)))
    h[4]=y
    for direction in (-1,1):
        yy=y.copy()
        for step in range(1,9):
            z=12+direction*(step-.5)
            change=map_coordinates(slope,[np.full_like(x,z),x,yy],order=1)
            yy+=direction*np.clip(gaussian_filter1d(change,2),-1,1)
            if step%2==0:
                h[4+direction*(step//2)]=yy
    if h.min()<2 or h.max()>158 or np.max(abs(np.diff(h,axis=1)))>4:
        return None,'geometry refusal'
    grid=np.stack((np.broadcast_to(x,h.shape),h,np.broadcast_to(np.arange(4,21,2)[:,None],h.shape)),-1)
    if np.min(map_coordinates(ct,np.moveaxis(grid[...,[2,0,1]],-1,0),order=1))<=1:
        return None,'missing CT support'
    out=((grid@basis+origin)*2+.5)[...,::-1].astype('<f4')
    if not np.isfinite(out).all() or not (out>0).all():
        raise ValueError('invalid mesh')
    if np.linalg.norm(out[4,0]-xyz(points)[0])>.01:
        raise ValueError('start moved')
    return out,'candidate'

def save(path,grid):
    path.mkdir()
    meta=dict(format='tifxyz',type='seg',uuid=path.stem,name=path.stem,
              volume=SCAN,level=0,scale=[.25,.25],
              bbox=[grid.min((0,1)).tolist(),grid.max((0,1)).tolist()])
    (path/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    for k,axis in enumerate('xyz'):
        file=path/(axis+'.tif')
        tifffile.imwrite(file,grid[...,k],metadata=None)
        if not np.array_equal(tifffile.imread(file),grid[...,k]):
            raise IOError('TIFXYZ mismatch')

def run(source,folder,out,reviews=None,benchmark=False):
    groups=dict(rows(source,benchmark))
    fits=json.loads((folder/'ct.json').read_text())
    if fits.keys()!=groups.keys():
        raise ValueError('different site list')
    if benchmark:
        verify(folder)
        with (folder/'queue.csv').open(newline='') as f:
            selected={r['id']:r['ct'] for r in csv.DictReader(f)
                      if r['decision']=='none' and r['ct']!='none'}
    else:
        selected=review(reviews,groups)
    pins=json.loads((folder/'pins.json').read_text())
    out.mkdir()
    results=[]
    for key,pick in selected.items():
        pts=groups[key]
        fit=fits[key]
        if pick is None:
            results.append(dict(place=key,status='no selection'))
            continue
        ct,_=sample(pts,folder/'chunks',pins)
        if sha256(ct.astype('<f4').tobytes()).hexdigest()!=fit['section_sha256']:
            raise ValueError('changed section')
        grid,status=candidate(ct,pts,fit,pick)
        row=dict(place=key,status=status)
        if grid is not None:
            tag='unreviewed' if benchmark else 'candidate'
            save(out/(f'pr139-{key}-{tag}.tifxyz'),grid)
            row.update(shape=list(grid.shape[:2]),sha256=sha256(grid.tobytes()).hexdigest(),
                       length_mm=round(float(np.linalg.norm(np.diff(grid[4].astype(float),axis=0),axis=1).sum()*.002399),5),
                       end_um=round(float(np.linalg.norm(grid[4,-1]-xyz(pts)[1+NAMES.index(pick)])*2.399),2))
        results.append(row)
    (out/'manifest.json').write_text(json.dumps(dict(unreviewed_benchmark=benchmark,rows=results),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('source','folder','out'):
        p.add_argument(name,type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--reviews',type=Path)
    g.add_argument('--benchmark',action='store_true')
    run(**vars(p.parse_args()))
