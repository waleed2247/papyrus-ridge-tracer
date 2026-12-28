"""Geometry-only selection, no CT access. Usage: python draw.py /path/to/others"""
from pathlib import Path
import sys,hashlib,csv,json,collections
import numpy as np
from scipy.spatial.distance import cdist
import tifffile
from reg814.transform import coarse_to_mid,mid_to_fine
from exposure.audit import check, SHAPE
from boundary import RIM,frame,masked
BASE=Path(__file__).resolve().parent
FAMILIES=['20250925182632','20250925204843','20250926203608','20250929040153']
def h(x):return hashlib.sha256(x).hexdigest()
def draw(folder):
    source=json.loads((BASE/'mesh-hashes.json').read_text())
    records=list(csv.DictReader((BASE/'exposure/previous.csv').read_text().splitlines()))
    sites=[];coords=[];tally={}
    for sid in FAMILIES:
        paths=[(k,digest) for k,digest in source.items() if k.startswith(sid) and k.endswith('.tif')]
        if len(paths)!=3:raise ValueError('source file names')
        files=[folder/sid/Path(k).name for k,digest in sorted(paths)]
        for f,(_,digest) in zip(files,sorted(paths)):
            if h(f.read_bytes())!=digest:raise ValueError(str(f))
        g=np.stack([tifffile.imread(f) for f in files],axis=-1)
        order=[(r,k) for r in range(5,len(g)-5,11) for k in range(5,g.shape[1]-5,11)]
        order.sort(key=lambda rc:h(f'RIM814.v1|{sid}|{rc[0]}|{rc[1]}'.encode('ascii')))
        counts=collections.Counter()
        for r,k in order:
            if counts['selected']==4:break
            if any(v['sid']==sid and abs(int(v['row'])-r)<=10 and abs(int(v['column'])-k)<=10 for v in records):
                counts['screened']+=1;continue
            t=g[r-5:r+6,k-5:k+6]
            if (t<0).any() or not np.isfinite(t).all():counts['incomplete']+=1;continue
            try:
                t=masked(t);frame(t)
            except ValueError:counts['geometry']+=1;continue
            q=t[RIM]
            if any(cdist(q,other).min()*9.362<1500 for other in coords):
                counts['separation']+=1;continue
            u=check(0,q,300.)
            if not u['ok'] or u['mm']<.5:counts['native_exclusion']+=1;continue
            b=coarse_to_mid(q)
            if np.max(np.linalg.norm(b[:,:2]/(SHAPE[1,:2]*.5)-1,axis=1))>.88:
                counts['radial']+=1;continue
            v=check(1,b,300.)
            if not v['ok'] or v['mm']<.5:counts['second_exclusion']+=1;continue
            # Even outside the fine scan, exclude proximity to prior fine blocks.
            from exposure.audit import _tables
            z=mid_to_fine(b)
            blocks=_tables()[2][1]
            lower=np.floor(z.min(0)-300/1.129)
            upper=np.floor(z.max(0)+300/1.129)+1
            d=np.linalg.norm(np.maximum(np.abs(blocks-(upper+lower)*.5)-(upper-lower+1)*.5-64,0),axis=1).min()*1.129/1000
            if d<.5:counts['fine_exclusion']+=1;continue
            id=f'T{len(sites)+1:02d}'
            sites.append(dict(id=id,row=r,col=k,segment=sid,clearance_mm=[u['mm'],v['mm'],float(d)],
                xyz_sha256=h(t.astype('<f8').tobytes())))
            counts['selected']+=1;coords.append(q)
        tally[sid]=dict(counts)
    if not sites:raise RuntimeError('no sites, no test')
    out=BASE/'draw'
    out.mkdir(exist_ok=False)
    for site,q in zip(sites,coords):
        tile=np.full((11,11,3),-1.);tile[RIM]=q
        np.save(out/(site['id']+'.npy'),tile)
    (out/'sites.json').write_text(json.dumps(sites,indent=2)+'\n')
    (out/'tally.json').write_text(json.dumps(tally,indent=2)+'\n')
    print(tally,flush=True)
    if len(coords)>1:print('Min rim-vertex separation, mm',min(cdist(a,b).min() for j,a in enumerate(coords) for b in coords[:j])*.009362)
if __name__=='__main__':draw(Path(sys.argv[1]))
