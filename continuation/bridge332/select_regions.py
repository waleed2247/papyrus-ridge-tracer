"""Locate uncertain, fully populated runs. Never use labels or test predictions."""
import argparse
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from scipy.ndimage import minimum_filter
from scipy.spatial import cKDTree
from tifffile import imread

REV = "9e9e61e72201efe08045a73d6d4b9b3de830f5ba"
ROOT = f"https://raw.githubusercontent.com/brilliantnodes/sheetstack/{REV}/pages/"
PINS = {
    "a": "90483401d8948566f886741c1d4ec2ccf8f083631fe764127a12f6def458a1e9",
    "b": "32bf271227cc2e2b4674e2761f1eca68f519e5d14d3eae07bb3b55be05644310",
}
MM = .002399

def get(folder, k):
    path = folder / (k+".zip")
    if not path.exists():
        with urlopen(ROOT + f"PHerc0332_{k}.zip", timeout=120) as response:
            raw = response.read()
        if sha256(raw).hexdigest() != PINS[k]:
            raise ValueError("Unexpected archive")
        with path.open("xb") as f:
            f.write(raw)
    if sha256(path.read_bytes()).hexdigest() != PINS[k]:
        raise ValueError("Unexpected local archive")
    return path

def runs(a,mask,wind):
    valid = np.isfinite(a).all(-1) & (a>0).all(-1)
    if np.any((mask!=0) & ~valid):
        raise ValueError("Mask includes missing positions")
    certain = minimum_filter((valid & (mask!=0)).astype('u1'), (3,3), mode='constant')>0
    unknown = minimum_filter((valid & (mask==0)).astype('u1'), (3,1), mode='constant')>0
    for n in (3,4,5):
        # Two 3x3 banks, separated by n low-confidence columns, all on the same rows.
        y,l = np.where(certain[:,:-n-3] & certain[:,n+3:])
        l+=1
        r=l+n+1
        keep = np.all([unknown[y,l+i] for i in range(1,n+1)],0)
        for j in np.where(keep)[0]:
            v,u,t = map(int,(y[j],l[j],r[j]))
            roi = np.s_[v-1:v+2,u-2:t+3]
            p = a[roi].astype(float)
            turns = wind[roi]
            if not np.isfinite(turns).all() or turns.min()<0 or np.ptp(turns)>.05:
                continue
            left,right = p[1,2],p[1,-3]
            span = np.linalg.norm(left-right)*MM
            if not .6<=span<=1.3:
                continue
            steps = np.concatenate([np.linalg.norm(np.diff(p,axis=ax),axis=-1).ravel() for ax in (0,1)])
            if steps.min()<32 or steps.max()>128:
                continue
            yield v,u,t,n,span,left,right

def collect(folder):
    records=[]
    pages=[]
    for k in PINS:
        with ZipFile(get(folder,k)) as z:
            for name in sorted(x for x in z.namelist() if x.endswith('/meta.json')):
                info = json.loads(z.read(name))
                page=info['uuid']
                if info['scale']!=[.0125,.0125]:
                    raise ValueError('Unexpected grid')
                def grid(key):
                    return imread(BytesIO(z.read(name[:-9]+key+'.tif')))
                xyz = np.stack([grid(k) for k in 'xyz'],-1)
                for row,l,r,n,span,left,right in runs(xyz,grid('mask'),grid('winding')):
                    records.append((page,row,l,r,n,span,left,right))
                pages.append(page)
    if sorted(pages)!=[f"page{i:03}" for i in range(1,20)]:
        raise ValueError('Expected exactly 19 pages')
    return records

def main(cache,output):
    cache.mkdir(exist_ok=True,parents=True)
    runs=collect(cache)
    mid=np.array([(r[6]+r[7])/2 for r in runs])
    tree=cKDTree(mid)
    skip=set()
    kept=[]
    with output.open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['site','page','row','left_col','right_col','uncertain_cols','chord_mm',
                   'left_x','left_y','left_z','right_x','right_y','right_z','mid_x','mid_y','mid_z'])
        for i,(page,v,l,r,n,span,a,b) in enumerate(runs):
            if i in skip:
                continue
            skip.update(tree.query_ball_point(mid[i],3/MM))
            kept.append(i)
            w.writerow([f'R{len(kept):03}',page,v,l,r,n,f'{span:.6f}',*[f'{x:.6f}' for x in [*a,*b,*mid[i]]]])
    print(len(runs),'screened in,',len(kept),'spaced apart,',len({runs[j][0] for j in kept}),'pages')
    print('minimum midpoint distance (mm)',cKDTree(mid[kept]).query(mid[kept],k=2)[0][:,1].min()*MM)
    print('sha256',sha256(output.read_bytes()).hexdigest())

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('cache',type=Path)
    cli.add_argument('output',type=Path)
    main(**vars(cli.parse_args()))
