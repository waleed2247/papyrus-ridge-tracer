from pathlib import Path
import numpy as np,json
d=next(Path().glob('ves*/outputs/trial-*/inspect-25'))
data=json.loads((d/'index.html').read_text().split('const {rows,display,tile}=')[1].splitlines()[0].rstrip(';'))['display']['814-25']
a=np.array(data['grids'])
faces=np.array(data['faces'])
center=np.array([4317,2985,3159])
def lines(tris,axis,plane):
 out=[]
 for t in tris:
  if not np.isfinite(t).all() or (t<0).any():continue
  ps=[]
  for p,q in zip(t,t[[1,2,0]]):
   if min(p[axis],q[axis])<=plane<max(p[axis],q[axis]):
    ps.append(p+(q-p)*(plane-p[axis])/(q[axis]-p[axis]))
  if len(ps)==2:out.append(ps)
 return np.array(out).reshape(-1,2,3)
def nearest(line,p):
 u=line[:,0];v=line[:,1]-u
 t=np.clip(((p-u)*v).sum(1)/np.maximum(1e-20,(v**2).sum(1)),0,1)
 q=u+t[:,None]*v
 return q[np.linalg.norm(q-p,axis=1).argmin()]
if __name__=='__main__':
 for axis in [2,1,0]:
  segs=[lines(g[faces],axis,center[axis]) for g in a]
  for i,l in enumerate(segs):
   p=nearest(l,center)
   print(axis,i,p.round(2),np.linalg.norm(p-nearest(segs[1-i],p)))

def z_at(tris,x,y):
 hits=[]
 for tri in tris:
  if not np.isfinite(tri).all() or (tri<0).any():continue
  b=np.vstack([tri[:,:2].T,[1,1,1]])
  if abs(np.linalg.det(b))<1.e-10:continue
  w=np.linalg.solve(b,[x,y,1])
  if min(w)>=-1.e-7:hits.append(float(w@tri[:,2]))
 return sorted(set(round(v,6) for v in hits))
if __name__=='__main__':
 for x,y,z,gap,ok in data['frames'][125:130]:
  print(x,y,z,gap,[z_at(g[faces],x,y) for g in a])
