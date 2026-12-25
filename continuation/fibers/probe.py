"""Exploratory edge-crossing fiber test on one public PHerc0139 failure."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator

from reg import scan_to_field, load_presence

sys.path[:0]=[str(Path(__file__).resolve().parent.parent),str(Path(__file__).resolve().parent.parents[1])]
from edge import approved
from edge_grid import frame
from ridge.trace import tracks, link, smooth

NAME='0139_w059__04_extend_side_k40_s40__L0'
BINS=(np.arange(-128,128),np.arange(-96,96),np.arange(-64,256))


def crop(band, values, offset):
    # Stack the local volume as transverse, normal, forward. One sample per scan voxel.
    basis=np.array(frame(band))
    origin=band[:,-1].mean(axis=0)
    axes=tuple(np.arange(a[0],a[-1]+2,8) for a in BINS)
    v,w,u=np.meshgrid(*axes,indexing='ij')
    grid=np.stack([u,v,w],-1)@basis+origin
    transform=RegularGridInterpolator(axes,scan_to_field(grid,offset))
    mask=np.empty(tuple(map(len,BINS)),bool)
    for i in range(0,len(mask),8):
        pts=np.stack(np.meshgrid(BINS[0][i:i+8],*BINS[1:],indexing='ij'),-1)
        field=transform(pts)
        if not ((field>=0)&(field<np.array(values.shape[::-1])-1)).all():
            raise ValueError('outside fiber field')
        sample=ndi.map_coordinates(values,np.moveaxis(field[...,::-1],-1,0),
                                   order=1,output=np.float32,cval=0)
        mask[i:i+8]=sample>=127.5
    # Spot check interpolation of the smooth registration in field coordinates.
    rng=np.random.default_rng(139)
    vv,ww,uu=points=np.stack([rng.choice(a,2048) for a in BINS])
    exact=scan_to_field(np.stack([uu,vv,ww],-1)@basis+origin,offset)
    error=np.linalg.norm(transform(points.T)-exact,axis=-1).max()
    if error>.01:
        raise ValueError('registration interpolation error')
    return mask


def chains(mask,join):
    p,labels=tracks(mask)
    if not len(p):
        return
    if join:
        p,labels=link(p,labels)
    p,labels=smooth(p,labels)
    cuts=np.flatnonzero(np.diff(labels))+1
    p=p+np.array([a[0] for a in BINS])
    for label,path in zip(labels[np.r_[0,cuts]],np.split(p,cuts)):
        yield int(label),path[:,[2,0,1]]


def crossing(track):
    # One monotone crossing per path. Require 12 scan voxels on each side of the edge.
    for t in (track,track[::-1]):
        for k in np.where((t[:-1,0]<=0)&(t[1:,0]>0))[0]:
            lo,hi=k,k+1
            while lo>0 and t[lo-1,0]<t[lo,0]:
                lo-=1
            while hi+1<len(t) and t[hi+1,0]>t[hi,0]:
                hi+=1
            if t[lo,0]<=-12 and t[hi,0]>=12:
                line=t[lo:hi+1]
                x=np.arange(-12,min(201,int(t[hi,0]))+1)
                yield np.column_stack([x,*[np.interp(x,line[:,0],line[:,j]) for j in (1,2)]])
                return


def depth_fn(band,extension):
    origin=band[:,-1].mean(axis=0)
    xyz=np.concatenate([band,extension],axis=1)
    uvw=(xyz-origin)@np.array(frame(band)).T
    return LinearNDInterpolator(uvw[...,:2].reshape(-1,2),uvw[...,2].ravel())


def first_alert(r):
    for i in range(len(r)-7):
        b=r[i:i+8]
        if (b>=6).all() or (b<=-6).all():
            return i+8
    return 0


def inspect(band,proposal,paths,seed_only=False):
    predicted=depth_fn(band,proposal)
    if seed_only:
        local=(band-band[:,-1].mean(axis=0))@np.array(frame(band)).T
        seed=LinearNDInterpolator(local[...,:2].reshape(-1,2),local[...,2].ravel())
    for key,line in paths:
        height=predicted(line[:,:2])
        stop=int(np.flatnonzero(np.r_[~np.isfinite(height),True])[0])
        if stop<25:
            continue
        d=line[:stop,2]-height[:stop]
        baseline=d[:13]
        if seed_only:
            baseline=line[:11,2]-seed(line[:11,:2])
        if not np.isfinite(baseline).all() or (np.abs(baseline)>6).any():
            continue
        anchor=np.median(baseline)
        yield key,line[:stop],anchor,first_alert(d[13:]-anchor)


def run(a):
    root=Path(__file__).resolve().parent.parent
    with np.load(a.cases/NAME/'arrays.npz',allow_pickle=False) as src:
        h=hashlib.sha256()
        for key in ('P','V','K','S'):
            h.update(np.ascontiguousarray(src[key]))
        if h.hexdigest()!=json.loads((root/'benchmark_pins.json').read_text())['cases'][NAME]:
            raise ValueError('wrong case grid')
    band,k,s=approved(a.cases/NAME)
    with np.load(a.pred/(NAME+'.npz'),allow_pickle=False) as q:
        np.testing.assert_array_equal(q['Q'][k],band.reshape(-1,3))
        if not q['VQ'][s].all():
            raise ValueError('incomplete proposal')
        proposed=q['Q'][s].reshape(40,40,3)
    values=load_presence()
    tally=[]
    rows=[]
    for offset in [0.,3.5]:
        mask=crop(band,values,offset)
        print('mask',offset,mask.mean(),flush=True)
        for join in (True,False):
            tr=list(chains(mask,join))
            paths=[(key,seg) for key,path in tr for seg in crossing(path)]
            selected=list(inspect(band,proposed,paths,a.seed_only))
            print('paths',offset,join,len(tr),len(paths),len(selected),flush=True)
            tally.append([offset,int(join),len(tr),len(paths),len(selected)])
            for key,line,anchor,alert in selected:
                rows.append((offset,join,key,line,anchor,alert))
    # Only now compare the already fixed paths and warnings with the withheld surface.
    with np.load(a.cases/NAME/'arrays.npz',allow_pickle=False) as z:
        ref=depth_fn(band,z['P'][s].reshape(40,40,3))
    results=[]
    for offset,join,key,line,anchor,alert in rows:
        p=line[13:]
        diff=p[:,2]-ref(p[:,:2])-anchor
        ctrl=first_alert(diff)
        gap=depth_fn(band,proposed)(p[:,:2])-ref(p[:,:2])
        xyz=p@np.array(frame(band))+band[:,-1].mean(0)
        results.append([offset,int(join),key,len(p),round(float(line[12,1]),2),
                        round(float(anchor),2),alert,ctrl,int(np.isfinite(diff).sum()),
                        round(float(np.nanmax(abs(gap))),2),round(float(xyz[:,2].min()),2),
                        round(float(xyz[:,2].max()),2)])
    a.out.mkdir(parents=True,exist_ok=False)
    for file,fields,groups in [
        ('support','offset joined paths crossing eligible',tally),
        ('warnings','offset joined path length across anchor warning reference_warning reference_sites max_gap min_z max_z',results)]:
        with (a.out/(file+'.csv')).open('x',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(fields.split())
            writer.writerows(groups)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('cases','pred','out'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--seed-only',action='store_true',help='Anchor to 11 samples inside the approved band')
    run(cli.parse_args())
