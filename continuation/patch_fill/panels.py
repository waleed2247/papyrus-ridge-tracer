"""Sample comparable surface renders and horizontal CT views of frozen examples."""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import map_coordinates

import ct_sample as ct
from read_gp import load
from read1667 import read
from evaluate import receipt


def dense(tile):
    # One row or column of UV cells becomes 16 samples. No contrast clipping here.
    axis=np.arange((len(tile)-1)*16+1)/16
    uv=np.meshgrid(axis,axis,indexing='ij')
    return np.stack([map_coordinates(a,uv,order=1) for a in tile.transpose(2,0,1)],-1)


def intersections(q,z):
    # Intersect both triangles in every grid cell with the displayed XY plane.
    a,b,c,d=q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]
    triangles=np.stack((np.stack((a,b,c),-2),np.stack((a,c,d),-2))).reshape(-1,3,3)
    lines=[]
    for tri in triangles:
        if not np.isfinite(tri).all(): continue
        cross=[]
        for p,r in zip(tri,tri[[1,2,0]]):
            if (p[2]<=z<r[2]) or (r[2]<=z<p[2]):
                cross.append(p[:2]+(z-p[2])/(r[2]-p[2])*(r[:2]-p[:2]))
        if len(cross)==2: lines.append(cross)
    return np.asarray(lines).reshape(-1,2,2)


def panels(scroll,meshes,p,cache):
    pitch=ct.PITCH_UM[scroll]
    z0=round(float(p[2]))
    zs=z0+np.array([-1.,0.,1.])*round(48/pitch)
    x=(np.arange(281)-140)*8/pitch
    z,y,x=np.meshgrid(zs,x+p[1],x+p[0],indexing='ij')
    xy=ct.sample(scroll,np.stack([x,y,z],-1),cache)
    output={'xy':xy,'zs':zs,'point':p}
    for i,tile in enumerate(meshes):
        xyz=dense(tile)
        valid=np.isfinite(xyz).all(-1)&(xyz>=0).all(-1)
        image=np.full(valid.shape,np.nan,dtype='f')
        image[valid]=ct.sample(scroll,xyz[valid],cache)
        output['surf'+str(i)]=image
        for j,plane in enumerate(zs):
            v=intersections(tile,plane)
            output[f'l{i}_{j}']=(v-p[:2])*pitch/8+140
    return output


def build(root,d,out):
    if receipt(d)!=json.loads((d/'lock.json').read_text()):
        raise ValueError('prediction receipt mismatch')
    out.mkdir(exist_ok=True)
    results=json.loads((d/'results.json').read_text())
    for split,scroll in [('paris','paris'),('interior','1667')]:
        sites=results[split]['0']['examples']
        for role in ('typical','gain','loss'):
            rec=sites[role]
            fname=out/(scroll+'-'+role+'.npz')
            r,c=int(rec['row']),int(rec['column'])
            i=rec['id']
            if scroll=='paris':
                ref=load(rec['segment'],root/'meshgp')[r-8:r+19,c-8:c+19]
            else:
                ref=read(root/'mesh1667',np.s_[r-8:r+19,c-8:c+19])[0]
                ref[(ref<0).any(-1)]=np.nan
            assert ref.shape==(27,27,3)
            assert np.array_equal(ref[8:19,8:19],np.load(d/(split+'.npy'),mmap_mode='r')[i])
            meshes=[ref]
            errors=[]
            for m in ('villa','ridge'):
                candidate=ref.copy()
                candidate[10:17,10:17]=np.load(d/f'{split}-{m}-0.npy',mmap_mode='r')[i]
                errors.append(float(np.linalg.norm(candidate[10:17,10:17].astype(float)-ref[10:17,10:17],axis=-1).max()*ct.PITCH_UM[scroll]))
                meshes.append(candidate)
            print(fname,errors,flush=True)
            content=panels(scroll,meshes,ref[13,13].astype(float),out/'chunks')
            np.savez_compressed(fname,errors=errors,**content)
    (out/'scans.json').write_text(json.dumps({s:ct.manifest(s,out/'chunks') for s in ct.LEVEL},sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
