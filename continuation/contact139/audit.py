"""Read-only audit of the delivered PHerc. 139 TIFXYZ patches. No CT, predictions or labels needed beyond delivered grids."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from uuid import UUID

import numpy as np
from scipy import ndimage as ndi
import tifffile

INPUT = '0f34334b46186881b85afe56df83380c6488aec2f8d91583e42360045666e384'
PITCH = .009362
STEP = 5.
M = 121
C = 60
SCAN = '20250728140407'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def length(x):
    return np.linalg.norm(x,axis=-1)


def normalized(x):
    return x/length(x)[...,None]


def dot(a,b):
    return np.sum(a*b,axis=-1)


def angle(a,b):
    return np.degrees(np.arccos(np.clip(dot(normalized(a),normalized(b)),-1.,1.)))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(folder,number,seed):
    require({f.name for f in folder.iterdir()}=={'meta.json','x.tif','y.tif','z.tif'},'file set')
    require(all(f.is_file() and not f.is_symlink() for f in folder.iterdir()),'invalid input file')
    meta=json.loads((folder/'meta.json').read_bytes())
    for key,value in dict(format='tifxyz',type='seg',volume=SCAN,scale=[.2,.2],name=f'{number:02d}').items():
        require(meta.get(key)==value,'bad metadata '+key)
    grids=[]
    for axis in 'xyz':
        with tifffile.TiffFile(folder/(axis+'.tif')) as f:
            require(len(f.pages)==1,'page count')
            p=f.pages[0]
            require(p.shape==(M,M) and p.dtype==np.dtype('f4') and p.samplesperpixel==1,'page shape/type')
            require(p.photometric==1 and ('Orientation' not in p.tags or p.tags['Orientation'].value==1),'image orientation')
            grids.append(p.asarray())
    raw=np.ascontiguousarray(np.stack(grids,-1),dtype='<f4')
    key=sha(raw.tobytes())
    require(str(UUID(hex=key[:32],version=4))==meta['uuid'],'bad UUID')
    P=raw.astype(float)
    valid=(P>0).all(axis=-1)
    require(np.isfinite(P).all() and (P[~valid]==-1).all(),'invalid sentinel')
    require((P[valid]<np.array([6621,6621,20974])).all(),'outside volume')
    require(np.array_equal(P[C,C],seed),'wrong center')
    require(np.array_equal(meta['bbox'],np.array([P[valid].min(0),P[valid].max(0)])),'wrong bounding box')
    return P,valid,key


def boundary_distance(a,b):
    edges=b-a
    u=np.clip(-dot(a,edges)/dot(edges,edges),0,1)
    return length(a+u[:,None]*edges).min()


def geometry(P,v,seed):
    # Recover the exact graph mesh as a cell complex, not just a cloud of valid samples.
    q=v[1:,1:]&v[:-1,:-1]&v[1:,:-1]&v[:-1,1:]
    require(ndi.label(q)[1]==1 and q[C-1:C+1,C-1:C+1].all(),'disconnected quads or missing centre')
    H=np.pad(q,((1,1),(0,0))).astype(int)
    H=H[1:]+H[:-1]
    V=np.pad(q,((0,0),(1,1))).astype(int)
    V=V[:,1:]+V[:,:-1]
    h=np.pad(H==1,((0,0),(1,1))).astype(int)
    d=np.pad(V==1,((1,1),(0,0))).astype(int)
    degree=h[:,1:]+h[:,:-1]+d[:-1]+d[1:]
    require(np.isin(degree,[0,2]).all(),'non-manifold boundary vertex')
    require(np.array_equal(H>0,v[:,:-1]&v[:,1:]) and np.array_equal(V>0,v[:-1]&v[1:]),'isolated edge')
    require(np.array_equal(v,ndi.binary_dilation(np.pad(q,((0,1),(0,1))),structure=np.ones((2,2)),origin=(-1,-1))),'isolated vertex')
    euler=int(v.sum()-np.count_nonzero(H)-np.count_nonzero(V)+q.sum())
    require(euler==1,'non-disk topology')
    y,x=(np.indices(v.shape)-C)*STEP
    uv=np.stack([x,y],-1)
    P=P-seed
    r=length(P)
    require(r[v].max()<=300.005 and (length(uv)[v]<=300.).all(),'outside disk')
    require(np.unique(P[v],axis=0).shape[0]==v.sum(),'duplicate vertex')
    # The chart has two fixed orthogonal 5-voxel steps, plus a height. Remove a linear
    # trend in each coordinate. The remaining 3D displacements must share one normal.
    B=np.linalg.lstsq(uv[v],P[v],rcond=None)[0]
    residual=P[v]-uv[v]@B
    eigen,axes=np.linalg.eigh(residual.T@residual)
    n=axes[:,-1] if eigen[-1]>1e-3 else normalized(np.cross(*B))
    if n@np.cross(*B)<0:
        n=-n
    frame=B-(B@n)[:,None]*n
    require(np.max(abs(frame@frame.T-np.eye(2)))<2e-5,'chart distortion')
    err=length(P[v]-np.outer(P[v]@n,n)-uv[v]@frame)
    require(np.max(err)<.01,'coordinates not a graph')
    edge_length=np.r_[length(np.diff(P,axis=0)[V>0]),length(np.diff(P,axis=1)[H>0])]
    # All 4 combinations of three corners, so both triangle splits are checked.
    corners=[P[:-1,:-1][q],P[:-1,1:][q],P[1:,1:][q],P[1:,:-1][q]]
    c=np.stack(corners,axis=1)
    f=np.roll(c,-1,axis=1)-c
    g=np.roll(c,1,axis=1)-c
    normals=np.cross(f,g)
    signed=normals@n
    require((signed>0).all(),'inverted or collapsed triangle')
    require(np.max(abs(signed-25))<.10,'non-uniform projected area')
    sing=np.linalg.svd(np.stack([f,g],axis=-1)/STEP,compute_uv=False)
    # Adjacent-triangle normals. Main split across top left to bottom right.
    ul,ur,br,bl=[np.zeros((*q.shape,3)) for _ in range(4)]
    for i,N in enumerate((ul,ur,br,bl)):
        N[q]=normals[:,i]
    bends=[]
    for first,second in ((ur,bl),(ul,br)):
        bends.extend(angle(first[q],second[q]))
    for first,second,ok in ((ur[:,:-1],bl[:,1:],q[:,:-1]&q[:,1:]),(bl[:-1],ur[1:],q[:-1]&q[1:]),
                            (br[:,:-1],ul[:,1:],q[:,:-1]&q[:,1:]),(br[:-1],ul[1:],q[:-1]&q[1:])):
        bends.extend(angle(first[ok],second[ok]))
    areas=length(normals).sum(axis=0)*.5
    boundary=[]
    for t in (P,uv):
        a=np.concatenate([t[:,:-1][H==1],t[:-1][V==1]])
        b=np.concatenate([t[:,1:][H==1],t[1:][V==1]])
        boundary.append(boundary_distance(a,b)*PITCH)
    heights=np.abs(P@n)
    def local_stop(mm):
        return heights[v&(length(uv)*PITCH<=mm)].max()
    return dict(vertices=int(v.sum()),quads=int(q.sum()),euler=euler,project_error_max=err.max(),
                min_projected_jac=signed.min()/25,stretch_max=sing[...,0].max(),stretch_min=sing[...,1].min(),
                edge_vox_min=edge_length.min(),edge_vox_p99=np.quantile(edge_length,.99),edge_vox_max=edge_length.max(),
                max_dihedral_deg=max(bends),p99_dihedral_deg=np.quantile(bends,.99),
                max_tilt_deg=angle(normals,n).max(),max_height_vox=heights[v].max(),
                near_250um_max_height_vox=local_stop(.25),near_500um_max_height_vox=local_stop(.5),
                mesh_area_mm2=(areas[1]+areas[3])*PITCH**2,
                min_seed_to_boundary_mm=boundary[0],min_projected_radius_mm=boundary[1],max_seed_to_vertex_mm=r[v].max()*PITCH,
                missing_at_2mm=int(((length(uv)*PITCH<=2)&~v).sum()),
                missing_at_2500um=int(((length(uv)*PITCH<=2.5)&~v).sum()))


def run(csvpath,folder):
    require(sha(csvpath.read_bytes())==INPUT,'unexpected contacts')
    with csvpath.open(newline='') as f:
        data=list(csv.DictReader(f))
    require([int(r['nr']) for r in data]==list(range(1,13)),'start sequence')
    require({p.name for p in folder.iterdir()}=={f'{n:02d}.tifxyz' for n in range(1,13)},'folder inventory')
    rows=[]
    for row in data:
        i=int(row['nr'])
        seed=np.array([int(row[k]) for k in 'xyz'])
        p,v,code=read(folder/f'{i:02d}.tifxyz',i,seed)
        metrics=geometry(p,v,seed)
        rows.append(dict(nr=i,xyz_sha256=code,**metrics))
    require(len({r['xyz_sha256'] for r in rows})==12,'duplicate grids')
    return rows


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input',type=Path)
    cli.add_argument('patches',type=Path)
    a=cli.parse_args()
    print(json.dumps(run(a.input,a.patches),indent=2))
