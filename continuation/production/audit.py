"""Offline consistency check using only the published tables and categorical maps.

No meshes, downloads or solver required. This checks the arithmetic and every
displayed error cell. It cannot verify the reference labels or rerun geometry.
"""
from base64 import b64decode
import csv
from decimal import Decimal as D
from io import BytesIO
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
ORDER=('0139_w056__07_extend_side_k40_s320__L0','0139_w057__07_extend_side_k40_s320__L1',
       '0139_w057__07_extend_side_k40_s320__L0','0139_w058__07_extend_side_k40_s320__L0',
       '0139_w058__07_extend_side_k40_s320__L1')
STEPS=(0,40,80,160,240,320)


def require(ok,context):
    if not ok:
        raise ValueError(context)


def maps(name):
    root=ET.parse(ROOT/name).getroot()
    frames=[]
    for el in root.iter('{http://www.w3.org/2000/svg}image'):
        url=el.attrib['{http://www.w3.org/1999/xlink}href']
        require(url.startswith('data:image/png;base64,'),name)
        with Image.open(BytesIO(b64decode(url.split(',')[1],validate=True))) as im:
            require(im.mode=='P' and im.size==(320,320),name)
            a=np.array(im)
            require(a.max()<=2,name)
            frames.append(a)
    require(len(frames)==20,name)
    return np.array(frames).reshape(5,4,320,320)


def rows(name):
    with (ROOT/name).open(newline='') as f:
        return list(csv.DictReader(f))


def index(name,methods):
    data=rows(name)
    result={(r['case'],r['method']):r for r in data}
    require(len(result)==len(data) and set(result)=={(c,m) for c in ORDER for m in methods},name)
    return result


def check(row,a):
    bad=a!=0
    count=int(bad.sum())
    tag=(row['case'],row['method'])
    require(count==int(row['bad']) and int((a==2).sum())==int(row['uncovered'])
            and int((a==1).sum())==int(row['distant']),tag)
    require(abs(count/1024-float(row['wrong_pct']))<=.0050001 and
            int(row['failed'])==int(count>10240),tag)
    require(0<=D(row['connected_mm2'])<=D(row['passing_mm2'])<=D(row['total_mm2']),tag)
    for left,right in zip(STEPS,STEPS[1:]):
        require(bad[:,left:right].sum()==int(row[f'errors_{left}_{right}']),tag)
    return bad


def review():
    direct=('growpatch','snap','smooth')
    ct=('pilot','wide','transport','expanded')
    table=index('direct.csv',direct)
    compare=index('direct-check.csv',direct)
    controls=index('ct.csv',ct)
    require(rows('first-two.csv')==rows('direct.csv')[:6],'first two changed')
    runs=rows('runs.csv')
    require(tuple(r['case'] for r in runs)==ORDER,'trial order')
    for t in runs:
        name=t['case']
        require(t['registered_sha256']==table[name,'growpatch']['xyz_sha256']
                and t['smooth_export_sha256']==table[name,'smooth']['xyz_sha256']
                and t['known']=='12800' and t['solve']=='102400'
                and D(t['coverage'])==1 and D(t['smooth_max_vox'])<=2,name)
    grid=maps('direct.svg')
    other=maps('errors.svg')
    for i,name in enumerate(ORDER):
        base=table[name,'growpatch']
        for j,method in enumerate(direct):
            r=table[name,method]
            g=compare[name,method]
            for field in g.keys() & r.keys():
                require(r[field]==g[field],(name,method,field))
            bad=check(r,grid[i,j])
            old=grid[i,0]!=0
            fixed=old&~bad
            hurt=~old&bad
            require(fixed.sum()==int(r['repaired']) and hurt.sum()==int(r['damaged']),(name,method))
            if method=='smooth':
                require(np.array_equal(fixed.astype(int)+2*hurt,grid[i,3]),name)
            if j:
                passed=(D(r['score'])>D(base['score']) and fixed.sum()>=hurt.sum()
                        and D(r['connected_mm2'])>=D(base['connected_mm2']))
                require(str(passed)==r['passed'],(name,method,'criteria'))
            require(D(r['max_vox'])<=2 and int(r['valid_nodes'])==102400,(name,method))
        for j,method in enumerate(ct):
            candidate=controls[name,method]
            check(candidate,other[sorted(ORDER).index(name),j])
            for col in ('published_G_score','published_G_wrong_pct','total_mm2'):
                require(candidate[col]==base[col],(name,method,col))
    for method in direct+ct:
        data=[(table if method in direct else controls)[name,method] for name in ORDER]
        print(method,'mean score',mean(D(r['score']) for r in data),
              'failures',sum(int(r['failed']) for r in data),
              'errors',sum(int(r['bad']) for r in data),
              'connected mm2',sum(D(r['connected_mm2']) for r in data))
    print('Verified 35 error maps and five paired change maps.')


if __name__=='__main__':
    review()
