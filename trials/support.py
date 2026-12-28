from pathlib import Path
import csv,numpy as np,tifffile
from surface import INSIDE
root=next(Path().glob('PHerc0139_start*10700'))
for f in ['marker','red']:
 rows=list(csv.DictReader(open(f+'.csv')))
 for w in range(68,73):
  s=tifffile.imread(root/f'segments/w{w:03}/support.tif')
  for r in rows:
   if int(r['w'])!=w:continue
   i,j=int(r['row']),int(r['col'])
   t=s[i-15:i+16:3,j-15:j+16:3]
   assert t.shape==(11,11) and np.isfinite(t).all()
   r['unchecked_rim_72']=int((t[~INSIDE]<.05).sum())
   r['unchecked_interior_49']=int((t[INSIDE]<.05).sum())
   if r['place'] in ['655','1019','2351','7','121','9','78']:print(f,r['place'],r['unchecked_rim_72'],r['unchecked_interior_49'])
 ok=[r for r in rows if r['result3']=='geometry only']
 print(f,len(ok),sum(r['unchecked_rim_72']==0 for r in ok),sum(r['unchecked_rim_72']==0 and float(r['support'])>=.05 for r in ok))
 with open(f+'-audit.csv','w') as fp:
  c=csv.DictWriter(fp,fieldnames=rows[0]);c.writeheader();c.writerows(rows)
