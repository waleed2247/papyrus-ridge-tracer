"""Explore early disagreements on long PHerc. 139 runs with already published maps."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys

import numpy as np
from locate import locate

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from audit import ORDER, maps, require, review, rows

CT=('wide','transport','expanded')


def validated(path, row):
    with np.load(path,allow_pickle=False) as f:
        q,v=f['Q'],f['VQ']
    require(q.shape==(424,424,3) and v.shape==q.shape[:2] and v.dtype==bool and
            np.array_equal(v,(q>0).all(2)) and (q[~v]==-1).all() and
            int(v.sum())==int(row['valid_nodes'])+12800 and
            hashlib.sha256(q[v].astype('<f4').tobytes()).hexdigest()==row['xyz_sha256'],
            'different prediction '+str(path))
    return q[52:372,12:372]


def find(work):
    table={(r['case'],r['method']):r for r in rows('ct.csv')+rows('direct.csv')}
    spacing={r['case']:float(r['half_spacing_vox'])*2 for r in rows('transport-check.csv')}
    for trial,name in zip('ABCDE',ORDER,strict=True):
        gp=work/('gp1' if trial=='A' else 'gp'+trial)
        g=validated(gp/(name+'.npz'),table[name,'growpatch'])
        for m in CT:
            a=validated(work/'fits'/m/(name+'.npz'),table[name,m])
            try:
                whole=locate(a,g,40,spacing[name])
                status='accepted'
            except ValueError as e:
                if str(e) not in ('holes or irregular footprint','collapsed or reversed grid line'):
                    raise
                status=str(e)
            point=locate(a[:,:80],g[:,:80],40,spacing[name])
            if status=='accepted' and point['crossed'] and point['col']<74:
                require((whole['row'],whole['col'])==(point['row'],point['col']),name)
            yield dict(trial=trial,case=name,method=m,full=status,row=point['row'],col=point['col'],
                       gap=round(point['median_gap_voxels'],9),half=round(spacing[name]/2,9),
                       crossed=int(point['crossed']))


def counts(points):
    review()
    gp=maps('direct.svg')
    ct=maps('errors.svg')
    for point,(name,m) in zip(points,((n,m) for n in ORDER for m in CT),strict=True):
        i=ORDER.index(name)
        r=int(point['row'])
        c=int(point['col'])-40
        require(point['case']==name and point['method']==m and 'ABCDE'[i]==point['trial'] and
                5<=r<=314 and 5<=c<=34 and int(point['crossed'])==int(float(point['gap'])>=float(point['half'])),
                'bad position')
        rec=dict(point)
        for arm,image in [('ct',ct[sorted(ORDER).index(name),1+CT.index(m)]),
                          ('gp',gp[i,0]),('smooth',gp[i,2])]:
            mask=image!=0
            slab=mask[:,c-5:c+6]
            same_col=np.convolve(slab.sum(1),np.ones(11,dtype=int),mode='valid')
            rec[arm+'_center']=int(mask[r,c])
            rec[arm+'_bad']=int(slab[r-5:r+6].sum())
            rec[arm+'_mean']=round(float(same_col.mean()),5)
        yield rec


def records(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def store(path,data):
    with path.open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=data[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,help='PHerc. 139 workspace including all CT and GP fits')
    parser.add_argument('--out',type=Path,help='new destination directory')
    a=parser.parse_args()
    if bool(a.work)!=bool(a.out):
        parser.error('use both --work and --out to reproduce, or neither to check tables')
    if a.work:
        a.out.mkdir()
        store(a.out/'early139.csv',list(find(a.work)))
    folder=a.out or HERE
    result=list(counts(records(folder/'early139.csv')))
    if a.work:
        store(folder/'local139.csv',result)
    else:
        require([{k:str(v) for k,v in row.items()} for row in result]==records(folder/'local139.csv'),
                'changed counts')
    print('Verified 15 neighborhoods against the PHerc. 139 score maps.')
