"""Locate disagreements on differently sampled TIFXYZs in one isotropic XYZ frame."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import tifffile


def unit(v):
    return v/np.maximum(1e-12, np.linalg.norm(v,axis=-1,keepdims=True))


def dot(a,b):
    return (a*b).sum(-1)


def read(get):
    meta=json.loads(get('meta.json'))
    if meta.get('format')!='tifxyz':
        raise ValueError('requires tifxyz')
    arrays=[tifffile.imread(get(c+'.tif')) for c in 'xyz']
    if any(a.ndim!=2 or a.dtype.kind!='f' for a in arrays):
        raise ValueError('floating XYZ planes required')
    return np.stack(arrays,axis=2).astype(float),meta


def faces(q,valid):
    ids=np.stack(np.indices(valid.shape),axis=-1)
    ok=ndi.binary_erosion(valid,np.ones((3,3),bool))
    keep=ok[:-1,:-1]&ok[1:,:-1]&ok[1:,1:]&ok[:-1,1:]
    r,c=np.where(keep)
    if not len(r):
        raise ValueError('no interior quads')
    a,b,d,e=q[r,c],q[r+1,c],q[r+1,c+1],q[r,c+1]
    tri=np.concatenate([np.stack([a,b,d],1),np.stack([a,d,e],1)])
    uv=ids[r,c]
    ij=np.concatenate([uv,uv]).astype(float)
    return tri,ij


def project(p,n,tri,ij):
    """Closest interior orthogonal foot among 16 nearest triangle centroids."""
    tree=cKDTree(tri.mean(axis=1))
    a=tri[:,0]
    b=tri[:,1]-a
    c=tri[:,2]-a
    normal=unit(np.cross(b,c))
    bb,cc,bc=dot(b,b),dot(c,c),dot(b,c)
    det=bb*cc-bc*bc
    gap=np.full(len(p),np.nan)
    uv=np.full((len(p),2),np.nan)
    for start in range(0,len(p),4096):
        sub=slice(start,start+4096)
        t=tree.query(p[sub],k=min(len(tri),16))[1]
        v=p[sub,None]-a[t]
        vb,vc=dot(v,b[t]),dot(v,c[t])
        u=(vb*cc[t]-vc*bc[t])/np.maximum(det[t],1e-12)
        w=(vc*bb[t]-vb*bc[t])/np.maximum(det[t],1e-12)
        cos=np.abs(dot(n[sub,None],normal[t]))
        ok=(det[t]>1e-12)&(u>=-1e-7)&(w>=-1e-7)&(u+w<=1.0000001)&(cos>=.65)
        dist=np.where(ok,np.abs(dot(v,normal[t])),np.inf)
        k=(np.arange(len(t)),np.argmin(dist,axis=1))
        d=dist[k]
        good=d<=1000
        gap[sub]=np.where(good,d,np.nan)
        side=t[k]<len(tri)//2
        row=np.where(side,u[k]+w[k],u[k])
        col=np.where(side,w[k],u[k]+w[k])
        uv[sub]=np.where(good[:,None],ij[t[k]]+np.stack((row,col),1),np.nan)
    return gap,uv


def measure(first,second,pitch,step):
    """Distances in micrometres, output addresses in each original grid."""
    if not (np.isfinite([pitch,step]).all() and 0<pitch<=100 and 8<=step<=250):
        raise ValueError('check voxel pitch and grid step in micrometres')
    for q in (first,second):
        if q.ndim!=3 or q.shape[-1]!=3 or min(q.shape[:2])<5:
            raise ValueError('invalid grid size')
    def valid(q):
        return np.isfinite(q).all(-1)&(q>=0).all(-1)
    v=valid(first)
    source=ndi.binary_erosion(v,np.ones((3,3),bool))
    a=first.astype(float)*pitch
    b=second.astype(float)*pitch
    n=unit(np.cross(*np.gradient(a,axis=(0,1))))
    gap=np.full(v.shape,np.nan)
    uv=np.full(v.shape+(2,),np.nan)
    if source.any():
        gap[source],uv[source]=project(a[source],n[source],*faces(b,valid(second)))
    # About half a millimetre of support centered on each accepted vertex.
    k=max(1,round(240/step))
    w=2*k+1
    windows=np.lib.stride_tricks.sliding_window_view(np.pad(gap,k,constant_values=np.nan),(w,w))
    med=np.full_like(gap,np.nan)
    for i in range(len(v)):
        ok=np.isfinite(gap[i])&(np.isfinite(windows[i]).mean(axis=(1,2))>=.8)
        if ok.any():
            med[i,ok]=np.nanmedian(windows[i,ok],axis=(1,2))
    return med,uv


def locate(xyz,med,pitch,step,half=61.1):
    """One primary and two supplementary splits. Never uses a supplied origin."""
    w=2*max(1,round(480/step))+1
    lo=ndi.minimum_filter(np.where(np.isfinite(med),med,np.inf),w)
    hi=ndi.maximum_filter(np.where(np.isfinite(med),med,-np.inf),w)
    ok=(lo<half/2)&(hi>=half)&np.isfinite(med)&(med>=half)
    # Favor a clean break close to threshold with a near-contacting side.
    response=(np.minimum(hi,2*half)-lo)*np.exp(-abs(med-half)/half)
    picks=[]
    for _ in range(3):
        if not ok.any():
            break
        r,c=map(int,np.unravel_index(np.argmax(np.where(ok,response,-np.inf)),ok.shape))
        picks.append([r,c])
        ok &= np.linalg.norm(xyz-xyz[r,c],axis=2)*pitch>=1500
    return picks


def compare(a,b,pitch,step):
    med,uv=measure(a,b,pitch,step)
    picks=locate(a,med,pitch,step)
    return med,uv,picks


def digest(a):
    return sha256(np.ascontiguousarray(a,dtype='<f8').tobytes()).hexdigest()


def run(first,second,pitch,step):
    (a,ma),(b,mb)=[read(lambda c:(folder/c).read_bytes() if c.endswith('json') else BytesIO((folder/c).read_bytes())) for folder in (first,second)]
    for key in ('volume','level'):
        if key in ma and key in mb and ma[key]!=mb[key]:
            raise ValueError('conflicting '+key)
    m,uv,pts=compare(a,b,pitch,step)
    return dict(supported=int(np.isfinite(m).sum()),picks=[
        dict(first=[i,j],xyz=a[i,j].tolist(),second=uv[i,j].tolist(),gap_um=m[i,j]) for i,j in pts])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name,t in [('first',Path),('second',Path),('pitch',float),('step',float)]:
        cli.add_argument(name,type=t)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2,allow_nan=False))
