"""Run with PYTHONPATH pointing at continuation/patch_fill from Papyrus Ridge 83921b2."""
from pathlib import Path
import csv,json,hashlib,collections
import numpy as np
from propose import grow_io,candidate,INSIDE
from scipy.spatial import cKDTree
root=next(Path().glob('PHerc0139_start*10700'))
pts=json.load(open(root/'places_to_check.json'))['collections']['1']['points']
rows=[r for r in csv.DictReader(open(root/'places_to_check.csv')) if r['place'] in pts]
assert len(rows)==len(pts)==100
out=[]
for w in range(68,73):
 m=grow_io.read(root/f'segments/w{w:03}',volume='20260102150214-2.399um-0.2m-78keV-masked',level=0,pitch_um=2.399)
 assert m.meta['winding']==w and m.scale==(.05,.05)
 ix=np.flatnonzero(m.valid)
 tree=cKDTree(m.xyz.reshape(-1,3)[ix],leafsize=96,balanced_tree=False,compact_nodes=False)
 for j,r in enumerate(a for a in rows if int(a['winding'])==w):
  p=r['place']
  xyz=np.array([[float(r[k+t]) for k in 'xyz'] for t in ['','_ours','_AndreasHad04']])
  assert np.array_equal(pts[p]['p'],xyz[0]) and r['second_unroll']=='leaves too'
  d,idx=tree.query(xyz)
  y,x=map(int,np.unravel_index(ix[idx[0]],m.valid.shape))
  a=dict(place=p,w=w,row=y,col=x,marker_dist_vx=round(d[0],3),ours_dist_vx=round(d[1],3),support=float(m.channels['support.tif'][y,x]),agree=int(m.channels['others_agree.tif'][y,x]),separation_vx=round(np.linalg.norm(xyz[0]-xyz[1]),3),andreas_to_ours_vx=round(np.linalg.norm(xyz[2]-xyz[1]),3))
  for step in [1,3]:
   t=m.xyz[max(0,y-step*5):y+step*5+1:step,max(0,x-step*5):x+step*5+1:step]
   status='edge'
   q=None
   if t.shape==(11,11,3):
    if (t<0).any():status='incomplete'
    else:
     a[f'median{step}_um']=round(float(np.median([np.linalg.norm(np.diff(t,axis=k),axis=-1).ravel() for k in [0,1]])*2.399),3)
     try:q,edges=candidate(t,2.399)
     except ValueError as exc:status=str(exc)
     else:
      status='geometry only'
      a[f'max{step}_um']=round(float(np.linalg.norm(t-q,axis=-1).max()*2.399),3)
      a[f'centre{step}_um']=round(float(np.linalg.norm(t[5,5]-q[5,5])*2.399),3)
      a[f'to_marker{step}_vx']=round(float(np.linalg.norm(xyz[0]-q[5,5])),3)
   a[f'result{step}']=status
   if j==0 and step==3:
    np.savez('mark'+p+'.npz',xyz=xyz,t=t,q=q if q is not None else np.empty(0))
    print(a,flush=True)
  out.append(a)
 del tree,m,ix
with open('marker.csv','w') as f:
 c=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for a in out for k in a)))
 c.writeheader();c.writerows(out)
for k in ('result1','result3'):print(collections.Counter(a[k] for a in out))
