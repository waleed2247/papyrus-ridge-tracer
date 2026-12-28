from cuts import *
import csv,base64,io,hashlib
from PIL import Image
from propose import grow_io,candidate
def pic(pix):
 b=io.BytesIO();Image.fromarray(pix.astype('uint8')).save(b,format='PNG')
 return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def overlay(tris,axis,pos):
 idx=[i for i in range(3) if i!=axis]
 return (lines(tris,axis,pos[axis])[:,:,idx]-pos[idx]).round(3).tolist()
def export(name,frames):
 s=Path('view.txt').read_text().replace('/*DATA*/',json.dumps(frames,separators=(',',':'),allow_nan=False)).replace('TITLE',name)
 Path(name+'.html').write_text(s)
def ran():
 vdir=next(Path().glob('ves*/kit/**/PHerc0814/volumes/*.zarr/0'))
 v=np.empty((256,256,256),dtype=np.uint8)
 for z,y,x in np.ndindex(2,2,2):
  v[z*128:z*128+128,y*128:y*128+128,x*128:x*128+128]=np.fromfile(vdir/f'{23+z}/{22+y}/{32+x}',dtype='u1').reshape(128,128,128)
 frames=[]
 for axis in (2,1,0):
  for delta in [-3,-2,-1,0,1,2,3]:
   pos=center.copy();pos[axis]+=delta
   x,y,z=pos-[4096,2816,2944]
   slices=[slice(j-33,j+34) for j in [z,y,x]];slices[2-axis]=[x,y,z][axis]
   im=v[tuple(slices)]
   assert im.shape==(67,67)
   txt=f'PHerc. 814   /   Gap 25   /   X {pos[0]}   Y {pos[1]}   Z {pos[2]}'
   if axis==2:txt+=f"   /   Plane peak {data['frames'][pos[2]-3031][3]:.2f} vx"
   frames.append(dict(label=['YZ','XZ','XY'][axis]+' · '+ 'XYZ'[axis]+str(pos[axis]),desc=txt,img=pic(im),names=['CT Mend','Gapfill'],paths=[overlay(g[faces],axis,pos) for g in a]))
 export('CT-Mend-814',dict(frames=frames,start=3,title='A closer look at gap 25',credit='Vesuvius Challenge · PHerc. 814, 20250804134230 · 9.362 µm/voxel · Cropped raw CT and resectioned viewer triangles from eddieran/vesuvius-ct-mend 2e95fcd · CC BY-NC 4.0',note='Each view stays centred at X 4317, Y 2985, Z 3159 as you step along its normal. Axes increase right and down. The XY peak is for the entire section. At fixed X 4317, Y 2985, the two triangle meshes cross at Z 3160.15 and 3161.22. Keep export withheld until a human can trace the face through the bend.'))
def meshtri(t):
 u=t[:-1,:-1];v=t[:-1,1:];w=t[1:,1:];x=t[1:,:-1]
 return np.array([[u,v,w],[u,w,x]]).transpose(0,2,3,1,4).reshape(-1,3,3)
def abd():
 root=next(Path().glob('PHerc0139_start*10700'))
 pts=json.load(open(root/'places_to_check.json'))['collections']['1']['points']
 frames=[];metrics=[]
 for w in range(68,73):
  m=grow_io.read(root/f'segments/w{w:03}',volume='20260102150214-2.399um-0.2m-78keV-masked',level=0,pitch_um=2.399)
  for r in csv.DictReader(open('marker-audit.csv')):
   p=r['place']
   if int(r['w'])!=w or p not in ['655','1019','2351','7','121','9','78']:continue
   i,j=int(r['row']),int(r['col'])
   orig=m.xyz[i-15:i+16,j-15:j+16];t=orig[::3,::3]
   tris=[meshtri(orig),meshtri(t)];labels=['Native mesh','Every third vertex']
   if r['result3']=='geometry only':
    q,_=candidate(t,2.399);tris.append(meshtri(q));labels.append('Ridge · stride 3')
   pix=np.load('scan'+p+'.npy')
   for n,offset in enumerate([-20,-10,0,10,20]):
    pos=np.array(pts[p]['p'],int)+[0,0,offset]
    paths=[overlay(b,2,pos) for b in tris]
    distances=[]
    for b in tris:
     seg=lines(b,2,pos[2])
     distances.append(round(float(np.linalg.norm(nearest(seg,pos)-pos)),3) if len(seg) else None)
    metrics.append([p,*pos,*distances])
    txt=f"w{w:03}  /  #{p}  /  X {pos[0]}  Y {pos[1]}  Z {pos[2]}  /  R{i} C{j}  /  unchecked rim {r['unchecked_rim_72']}/72  /  "+('Ridge max change '+r['max3_um']+' µm' if len(tris)==3 else 'Stride 3 blocked · '+r['result3'])
    frames.append(dict(label=f"w{w:03} · #{p} · Z {pos[2]}",desc=txt,img=pic(pix[n]),names=labels,paths=paths))
 with open('local.csv','w') as f:
  writer=csv.writer(f);writer.writerow(['place','X','Y','Z','native_distance_vx','stride3_distance_vx','ridge_distance_vx']);writer.writerows(row+[None]*(7-len(row)) for row in metrics)
 export('PHerc139-Review',dict(frames=frames,start=2,title='Seven red markers on PHerc. 139',credit='Vesuvius Challenge · PHerc. 139, 20260102150214 · 2.399 µm/voxel · CT crops and modified overlays from TAUIL-Abd-Elilah/spiral-fit-repair v1.3 and Papyrus Ridge 83921b2 · CC BY-NC 4.0',note='The middle plane of each group is the exact VC3D marker. Each group covers ±20 native Z voxels. Compare the original with the coarser mesh first. Ridge changes only the coarse interior. Four cases lack a proposal due to missing inputs or rejected geometry. Support below 0.05 is unchecked. These are exploratory comparisons only.'))
ran();abd()
