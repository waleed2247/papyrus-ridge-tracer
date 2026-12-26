"""Where do new edits and label changes intersect earlier target sites?"""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import sys

import numpy as np
from check import HERE, masks
from new_cases import NAMES,ORIGINS
from new_grow import inventory
from verify import load
from edge import approved


def compute(old,work,folder):
    panels=masks(folder) if folder else None
    records=inventory(work)
    for t,name in NAMES.items():
        wind,r,c=ORIGINS[t]
        rr,cc=np.indices((320,320))
        r0=rr+r+52
        c0=cc+c+52
        previous=np.zeros((320,320),bool)
        for p in old.glob(f'0139_w{wind:03d}__*/case.json'):
            meta=json.loads(p.read_bytes())
            i,j=meta['origin']
            a,b=r0-i,c0-j
            with np.load(p.parent/'arrays.npz',allow_pickle=False) as data:
                prior=data['S']
            take=(a>=0)&(a<prior.shape[0])&(b>=0)&(b<prior.shape[1])
            previous[take]|=prior[a[take],b[take]]
        if previous.sum()!=int(records[t]['prior_target_intersection']):
            raise ValueError('overlap mismatch')
        seed,known,target=approved(work/'cases'/name)
        before,after=[load(work/arm/(name+'.npz'),seed,known,target)[0] for arm in ('smooth','local')]
        moved=(before[:,40:]!=after[:,40:]).any(-1)
        for label,use in [('previous',previous),('other',~previous)]:
            rec=dict(trial=t,target=label,sites=int(use.sum()),moved=int((moved&use).sum()))
            if panels:
                _,smooth,local,changed,_=panels[t]
                if not np.array_equal(moved,changed):
                    raise ValueError('movement mask mismatch')
                rec.update(fixed=int((smooth&~local&use).sum()),damaged=int((local&~smooth&use).sum()))
            yield rec


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('old_cases',type=Path)
    p.add_argument('work',type=Path)
    p.add_argument('--prediction-only',action='store_true')
    a=p.parse_args()
    rows=list(compute(a.old_cases,a.work,None if a.prediction_only else HERE/'additional'))
    w=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
