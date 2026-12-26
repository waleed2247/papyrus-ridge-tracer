"""Two endpoints to a candidate PHerc. 332 strip. No interior mesh or annotations."""
import argparse
from pathlib import Path
import json
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
import tifffile

import volume
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'production/transfer/divergence/ct_route'))
from trace import costs, STEPS, walk

UM=2.399
HALF=44
Z=20
DEPTH=np.arange(-HALF,HALF+1)

def frame(pair):
    p=np.asarray(pair,float)
    if p.shape!=(2,3) or not np.isfinite(p).all():
        raise ValueError('expected two XYZ points')
    u=p[1]-p[0]
    length=np.linalg.norm(u)
    if not 80<=length<=1600 or abs(u[2])>.5*length:
        raise ValueError('expected a near-axial span of 80 to 1600 native voxels')
    v=np.cross([0,0,1],u)
    v/=np.linalg.norm(v)
    w=np.cross(u/length,v)
    # Columns at approximately 4 native voxels, including both endpoints.
    base=np.linspace(*p,2*round(length/8)+1)
    return base,v,w

def grid(pair):
    b,v,w=frame(pair)
    return (b[None,:,None]+4*DEPTH[None,None,:,None]*v+
            4*np.arange(-Z,Z+1)[:,None,None,None]*w)

def solve(image, tangent=True):
    """Minimum-cost path from the centre of the first column to the last."""
    c=costs(image)
    width=c.shape[1]
    y=np.arange(width)[:,None]
    d=y+STEPS
    bad=(d<0)|(d>=width)
    d=np.clip(d,0,width-1)
    lo,hi=(y+d)//2,(y+d+1)//2
    k=np.arange(len(STEPS))
    if not tangent:
        # Independent intensity-only two-anchor control with the same curvature.
        smooth=gaussian_filter(image.astype(float),.95)
        residual=smooth-gaussian_filter(smooth,5)
        scale=np.sqrt(gaussian_filter(residual**2,6)+1.)
        ridge=np.clip(.55+.52*residual/scale,0,1)
        c=(1.6*(1-ridge[...,None])**2+.035*(STEPS/2.)**2).astype('f')
        c[smooth<=1]=100
    weight=(c[1::2,lo,k]+c[1::2,hi,k]+2*c[2::2,d,k])*.25
    weight[:,bad]=np.inf
    bend=(.20*(STEPS[:,None]-STEPS[None,:])**2).astype('f')
    val=np.full((width,len(STEPS)),np.inf,dtype='f')
    val[width//2]=0
    choices=[]
    for cost in weight[::-1]:
        nxt=val[d,k]+cost
        a=nxt[:,None,:]+bend
        choices.append(a.argmin(2))
        val=a.min(2)
    # Free initial slope. Only position is fixed at either end.
    path=[width//2]
    j=val[path[0]].argmin()
    for pick in reversed(choices):
        j=pick[path[-1],j]
        path.append(path[-1]+STEPS[j])
    if path[-1]!=width//2:
        raise ValueError('no route')
    return np.array(path)

def predict(ct,pair):
    b,v,w=frame(pair)
    if ct.shape!=(2*Z+1,len(b),2*HALF+1) or not np.isfinite(ct).all():
        raise ValueError('wrong or incomplete CT')
    view=gaussian_filter1d(ct.astype('f'),1.25,axis=0)[Z]
    y=solve(view)
    alt=solve(gaussian_filter(view,(1.8,1.35)))
    ix=np.arange(0,len(b),2)
    # Transport laterally along the tangent field estimated from CT.
    gz,_,gy=np.gradient(gaussian_filter(ct.astype('f'),1.1))
    avg=lambda a: gaussian_filter(a,(1.,3.,2.))
    slope=-avg(gz*gy)/(avg(gy*gy)+.5)
    h=np.empty((Z+1,len(ix)))
    h[Z//2]=y
    for sign in [-1,1]:
        q=y.astype(float)
        for step in range(1,Z+1):
            dz=Z+sign*(step-.5)
            change=map_coordinates(slope,[np.full_like(ix,dz,dtype=float),ix,q],order=1)
            q+=sign*np.clip(gaussian_filter1d(change,2),-1,1)
            if step%2==0:
                h[Z//2+sign*step//2]=q
    dz=np.arange(-Z,Z+1,2)[:,None]
    surface=b[ix]+(h-HALF)[...,None]*4*v+dz[...,None]*4*w
    contrast=np.percentile(view,95,axis=1)-np.percentile(view,5,axis=1)
    valid=bool(np.median(contrast)>=2 and h.min()>=2 and h.max()<=2*HALF-2 and
               np.max(abs(np.diff(h,axis=1)))<=4 and
               np.min(map_coordinates(ct,np.broadcast_arrays(Z+dz,ix,h),order=1))>1)
    stable=bool(valid and np.max(abs(y-alt))<=4)
    return surface.astype('<f4'),valid,stable

def write_mesh(path,surface):
    if surface.ndim!=3 or surface.shape[2]!=3 or not np.isfinite(surface).all() or np.min(surface)<=0:
        raise ValueError('bad geometry')
    path.mkdir()
    for k,p in zip('xyz',surface.transpose(2,0,1)):
        tifffile.imwrite(path/(k+'.tif'),p.astype('<f4'),metadata=None)
    flat=surface.reshape(-1,3)
    meta=dict(format='tifxyz',type='seg',uuid=path.stem,name=path.stem,scale=[.125,.125],
              volume='20251211183505',level=0,voxel_um=UM,scroll='PHerc0332',
              bbox=[flat.min(0).tolist(),flat.max(0).tolist()],status='review only')
    (path/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')

def run(points,cache,out):
    pair=np.asarray(points).reshape(2,3)
    coords=grid(pair)
    pins=volume.preload(cache,volume.keys(coords))
    ct=volume.sample(cache,coords,pins)
    surface,valid,stable=predict(ct,pair)
    out.mkdir(parents=True)
    if valid:
        write_mesh(out/'candidate.tifxyz',surface)
    report=dict(pair=pair.tolist(),valid=valid,stable=stable,chunks=pins)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('inspect in CT' if stable else 'manual review required' if valid else 'abstain')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('cache',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('points',nargs=6,type=float)
    run(**vars(cli.parse_args()))
