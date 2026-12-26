"""Prepare paired XY cuts and surface renders for local review. Authoring tool."""
import argparse
import base64
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
import tifffile

import compare
import volume
from bridge import UM

def patches(cache,subset):
    rows=list(compare.sites())
    for a in compare.select_regions.PINS:
        if not subset:
            break
        with ZipFile(compare.select_regions.get(cache,a)) as z:
            for name in sorted(x for x in z.namelist() if x.endswith('/meta.json')):
                page=json.loads(z.read(name))['uuid']
                cases=[r for r in rows if r['page']==page and r['site'] in subset]
                if not cases:
                    continue
                xyz=np.stack([tifffile.imread(BytesIO(z.read(name[:-9]+s+'.tif'))) for s in 'xyz'],-1)
                for r in cases:
                    y,l,h=[int(r[k]) for k in ['row','left_col','right_col']]
                    yield r['site'],xyz[y-1:y+2,l:h+1].astype(float)
                    subset.remove(r['site'])

def section(mesh,z):
    a,b,c,d=[mesh[i:i+mesh.shape[0]-1,j:j+mesh.shape[1]-1].reshape(-1,3) for i,j in ((0,0),(0,1),(1,0),(1,1))]
    tri=np.concatenate((np.stack([a,b,d],1),np.stack([a,c,d],1)))
    nex=np.roll(tri,-1,axis=1)
    mask=(tri[:,:,2]<=z)!=(nex[:,:,2]<=z)
    x,y=tri[mask],nex[mask]
    return (x+(y-x)*((z-x[:,2])/(y[:,2]-x[:,2]))[:,None]).reshape(-1,2,3)

def panel(pair,meshes):
    origin=pair.mean(0)
    u=pair[1]-pair[0]
    u[2]=0
    span=np.linalg.norm(u)
    u=u/span
    v=np.cross([0,0,1],u)
    width=int(np.ceil(span/4))+17
    height=91
    x,y=np.meshgrid(np.arange(width)-(width-1)/2,np.arange(height)-(height-1)/2)
    grid=origin+4*(x[...,None]*u+y[...,None]*v)
    cuts=np.stack([grid+[0,0,dz] for dz in (-32,0,32)])
    renders=[]
    for m in meshes:
        # Bilinear resampling of the surface for texture only.
        a,b=np.meshgrid(np.linspace(0,m.shape[1]-1,width-16),np.linspace(0,m.shape[0]-1,41))
        renders.append(np.stack([map_coordinates(t,[b,a],order=1) for t in m.transpose(2,0,1)],-1))
    return cuts,np.array(renders),np.stack([u,v])

def gray(a,lo,hi):
    return Image.fromarray(np.clip((a-lo)*245/max(1,hi-lo)+5,0,255).astype('u1')).convert('RGB')

def png(im):
    f=BytesIO()
    im.save(f,format='PNG')
    return base64.b64encode(f.getvalue()).decode()

def generate(cache,source,out,result,seed,count):
    compare.bench.lock(out,True)
    keys=[p.stem for p in sorted(out.glob('R*.tifxyz'))][:count]
    groups={}
    chunks=set()
    for k,original in patches(source,set(keys)):
        with np.load(out/(k+'.npz')) as f:
            compare.verify(out,k,f)
            pair=f['pair']
            flip=sha256((seed+k).encode()).digest()[0]%2
            meshes=[original,f['surface'].astype(float)][::1-2*flip]
            cuts,renders,basis=panel(pair,meshes)
            groups[k]=(flip,pair,meshes,cuts,renders,basis)
            chunks.update(volume.keys(cuts))
            chunks.update(volume.keys(renders))
    if len(groups)!=len(keys) or not groups:
        raise ValueError('missing pairs')
    print(len(groups),'paired sites,',len(chunks),'CT chunks',flush=True)
    pins=volume.preload(cache,chunks)
    result.mkdir(parents=True)
    records=[]
    for k in keys:
        flip,pair,meshes,cuts,renders,basis=groups[k]
        ct=volume.sample(cache,cuts,pins)
        texture=volume.sample(cache,renders,pins)
        lo,hi=np.percentile(ct,[1,99])
        h,w=ct.shape[1:]
        origin=pair.mean(0)
        records.append(dict(site=k,xyz=np.round(origin).astype(int).tolist(),ct=[png(gray(img,lo,hi)) for img in ct],
                            um=4*UM,surface=[png(gray(t,lo,hi)) for t in texture],paths=[]))
        for mesh in meshes:
            tracks=[]
            for cut in cuts:
                cross=section(mesh,cut[0,0,2])
                xy=((cross-origin)@basis.T)/4+[w/2,h/2]
                tracks.append(xy.round(3).tolist())
            records[-1]['paths'].append(tracks)
    template=Path(__file__).with_name('review.html').read_text()
    (result/'review.html').write_text(template.replace('/*CASES*/[]',json.dumps(records,separators=(',',':'))))
    with (result/'key.csv').open('x') as f:
        f.write('site,papyrus\n')
        for k in keys:
            f.write(k+','+('A' if groups[k][0] else 'B')+'\n')
    print('review cases',len(records))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ['cache','source','out','result']:
        cli.add_argument(name,type=Path)
    cli.add_argument('--seed',default='pherc332')
    cli.add_argument('--count',type=int,default=166)
    generate(**vars(cli.parse_args()))
