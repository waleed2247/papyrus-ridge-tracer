from pathlib import Path
import numpy as np
import ct_sample as ct
ct.SCAN['139']='20260102150214'
ct.PITCH_UM['139']=2.399
ct.LEVEL['139']=0
ct.SHAPE_ZYX['139']=(76953,26511,26511)
ct.URL['139']=Path('url').read_text().strip()
ct.ZARRAY_SHA['139']='f6c769e82435da8ff855923dcfbe7fd0fc0359b9468a7b8e3736f15b03ba661b'
import csv, json
root=next(Path().glob('PHerc0139_start*10700'))
pts=json.load(open(root/'places_to_check.json'))['collections']['1']['points']
rows=[r for r in csv.DictReader(open(root/'places_to_check.csv')) if r['place'] in pts]
for w in [69,70]:
 r=next(a for a in rows if a['place']=={69:'2351',70:'121'}[w])
 x,y,z=map(int,[r[k] for k in 'xyz'])
 Z,Y,X=np.meshgrid(z+np.arange(-20,21,10),np.arange(y-160,y+161),np.arange(x-160,x+161),indexing='ij')
 try:
  a=ct.sample('139',np.stack([X,Y,Z],-1),Path('chunks'))
  np.save('scan'+r['place'],a.astype('u1'))
  print(w,np.percentile(a,[1,99]),flush=True)
 except Exception as e:print(str(e),flush=True)
