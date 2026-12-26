"""Choose an existing CT mesh from one extra landmark, without deforming it."""
import numpy as np


def distance(points, mesh):
    """Minimum 3D distance to the extension, including the seam quads."""
    p = np.asarray(points, dtype=float)
    q = np.asarray(mesh, dtype=float)
    if p.ndim != 2 or p.shape[1]!=3 or not np.isfinite(p).all():
        raise ValueError('expected finite XYZ triplets')
    if q.shape!=(40,80,3) or not np.isfinite(q).all() or (q<0).any():
        raise ValueError('expected complete mesh')
    q = q[:,39:]
    a,b,c,d = q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]
    t = np.stack((a,b,c,a,c,d),2).reshape(-1,3,3)
    a,b,c = t.transpose(1,0,2)
    def dot(x,y):
        return np.sum(x*y,axis=-1)
    n = np.cross(b-a,c-a)
    n2 = dot(n,n)
    if np.any(n2<1.e-12):
        raise ValueError('collapsed triangle')
    delta = p[:,None]-a
    plane = dot(delta,n)**2/n2
    inside = np.ones_like(plane,dtype=bool)
    best = np.full_like(plane,np.inf)
    for u,v in ((a,b),(b,c),(c,a)):
        edge = v-u
        local = p[:,None]-u
        inside &= dot(np.cross(edge,local),n)>=0
        offset = np.clip(dot(local,edge)/dot(edge,edge),0,1)
        err = local-offset[...,None]*edge
        best = np.minimum(best,dot(err,err))
    return np.sqrt(np.where(inside,plane,best).min(axis=1))


def choose(meshes, point):
    """Return mesh name and distances in L2 voxels. Caller checks guide provenance."""
    order = [m for m in ('wide','joint','pilot') if m in meshes]
    if not order or set(order)!=set(meshes):
        raise ValueError('unexpected choices')
    d = {m:float(distance([point],meshes[m])[0]) for m in order}
    return min(d,key=d.get),d
