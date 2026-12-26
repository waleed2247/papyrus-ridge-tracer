"""Rank precomputed CT alternatives. No reference or guide is needed for ranking."""
from pathlib import Path
import csv
import hashlib
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
JOINT = HERE.parent
sys.path[:0] = [str(JOINT),str(JOINT.parent)]
from guide import choose

MODES = ('wide','joint','pilot')
CONDITIONS = ('center','minus','plus')
MARGIN = 3.0
HALF = 13 * 9.4 / 9.596 / 2


def load(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def write(path, records):
    with path.open('x',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(records)


def meshes(pred, record):
    name=record['patch']
    if not name or Path(name).name!=name:
        raise ValueError('unsafe name')
    out={}
    with np.load(pred/(name+'.npz'),allow_pickle=False) as src:
        for m in MODES:
            q=src[m]
            if (q.shape!=(40,80,3) or q.dtype!=np.dtype('<f4') or not np.isfinite(q).all()
                    or not (q>0).all() or hashlib.sha256(q.tobytes()).hexdigest()!=record[m]):
                raise ValueError('bad prediction '+name+' '+m)
            if out and not np.array_equal(q[:,:40],out['wide'][:,:40]):
                raise ValueError('inconsistent seed')
            if m!='pilot' and record[m+'_refused'] not in ('0','1'):
                raise ValueError('bad status')
            if m!='pilot' and record[m+'_refused']=='1' and record[m]!=record['pilot']:
                raise ValueError('bad fallback')
            out[m]=q
    return out


def rank_one(q):
    """Prioritize decisions likely to affect more than a few positions.

    Corresponding vertices are available because all paths use the same
    checked edge and advance the same nominal distance. The scores are
    proxies. Parametrization changes can also separate vertices.
    """
    def gap(a,b):
        return np.linalg.norm(q[a][:,40:].astype(float)-q[b][:,40:].astype(float),axis=2)
    d=gap('wide','joint')
    # One soft vote per target position. Reach one vote at half a sheet.
    mass = np.minimum(d/HALF,1.).mean()
    # A small margin between predictions near the guide is hard to resolve.
    local = np.median(d[15:26,24:35])
    priority = mass*min(1.,local/(2*MARGIN))
    peak = max(d.max(),gap('wide','pilot').max(),gap('joint','pilot').max())
    return dict(priority=round(float(priority),9),peak=round(float(peak),9))


def action(distances,guard=True):
    if (set(distances)!=set(MODES) or
            not all(np.isfinite(x) and x>=0 for x in distances.values())):
        raise ValueError('invalid distances')
    best=min(MODES,key=distances.get)
    if guard and distances['wide']-distances[best]<=MARGIN:
        return 'wide'
    return best


def apply(mark, q):
    if mark is None:
        return 'wide',{}
    _,distances=choose(q,mark)
    return action(distances),distances


def queue(pred, records):
    if len({r['patch'] for r in records})!=len(records) or not records:
        raise ValueError('empty or duplicate inventory')
    items=[dict(group=r['group'],patch=r['patch'], **rank_one(meshes(pred,r))) for r in records]
    for key in ('priority','peak'):
        for j,v in enumerate(sorted(items,key=lambda t:(-t[key],t['patch'])),1):
            v[key+'_rank']=j
    return sorted(items,key=lambda t:t['priority_rank'])


if __name__=='__main__':
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    p.add_argument('pred',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--cohort',choices=['comparison','development','new'],default='comparison')
    a=p.parse_args()
    records=load(a.pred/'predictions.csv')
    if a.cohort!='new':
        if records!=load(JOINT/'predictions.csv'):
            raise ValueError('unexpected prior predictions')
        records=[r for r in records if (r['group']=='g')==(a.cohort=='development')]
    write(a.output,queue(a.pred,records))
