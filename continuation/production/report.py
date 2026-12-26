"""Paired intervention counts, geometry changes and all prescribed comparisons."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import hashlib
import json
from statistics import mean

import numpy as np
from continuous import CASES
from check_direct import paths
from growpatch import TRIALS

DIRECT=('growpatch','snap','smooth')
TRACKERS=('pilot','wide','transport','expanded')


def read(folder):
    with (folder/'scores.csv').open(newline='') as f:
        return list(csv.DictReader(f))


def save(dest,rows):
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def data(score,folder,fit):
    file=score['case']+'.npz'
    with np.load(folder/file,allow_pickle=False) as f:
        mask=f['bad']
        covered=f['covered']
    with np.load(fit/file,allow_pickle=False) as f:
        v=f['VQ']
        q=f['Q'][v].astype('<f4')
    if (mask.shape!=(320,320) or mask.sum()!=int(score['bad'])
            or (~covered).sum()!=int(score['uncovered'])
            or hashlib.sha256(q.tobytes()).hexdigest()!=score['xyz_sha256']):
        raise ValueError('mismatched map or prediction')
    return mask,q.astype(float)


def intervention(w,trial):
    label=TRIALS[trial]
    prefix,dirs=paths(w,trial)
    gp=dirs[0]
    rep=json.loads((gp/'run/report.json').read_bytes())
    if rep['growpatch_failed'] or rep['solve_cells']!=102400 or rep['covered']<=0:
        raise ValueError('invalid GrowPatch run')
    rows=[]
    for key,fit in zip(DIRECT,dirs,strict=True):
        folder=w/(prefix+key)
        row,=read(folder)
        if row['case']!=label or row['method']!=key:
            raise ValueError('wrong trial')
        bad,q=data(row,folder,fit)
        q=q.reshape(320,360,3)
        if key=='growpatch':
            base=q
            prior=bad
            before=row
        if not np.array_equal(q[:,:40],base[:,:40]):
            raise ValueError('moved start')
        delta=q-base
        lengths=np.linalg.norm(delta[:,40:],axis=-1)
        diff=np.r_[np.linalg.norm(np.diff(delta[:,40:],axis=0),axis=2).ravel(),
                   np.linalg.norm(np.diff(delta[:,39:],axis=1),axis=2).ravel()]
        if lengths.max()>2:
            raise ValueError('excessive correction')
        fixed=int((prior&~bad).sum())
        harmed=int((~prior&bad).sum())
        passed=(float(row['score'])>float(before['score']) and fixed>=harmed and
                float(row['connected_mm2'])>=float(before['connected_mm2']))
        rows.append(dict(**row,coverage_before_placement=rep['covered'],repaired=fixed,
                         damaged=harmed,moved=int((lengths>0).sum()),
                         max_vox=round(float(lengths.max()),6),
                         p95_change_vox=round(float(np.percentile(diff,95)),6),
                         passed='baseline' if key=='growpatch' else str(passed)))
    return rows


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path)
    cli.add_argument('dest',type=Path)
    cli.add_argument('--first-two',action='store_true')
    a=cli.parse_args()
    w=a.work
    a.dest.mkdir()
    rows=[]
    for key in TRACKERS:
        folder=w/('scored-'+key)
        group=read(folder)
        if [r['case'] for r in group]!=CASES or any(r['method']!=key for r in group):
            raise ValueError('incomplete trial')
        for r in group:
            data(r,folder,w/'fits'/key)
        print(key,'mean, failed, bad, output vertices, connected area',
              round(mean(float(r['score']) for r in group),4),
              *(sum(int(r[k]) for r in group) for k in ('failed','bad','valid_nodes')),
              round(sum(float(r['connected_mm2']) for r in group),6))
        rows.extend(group)
    save(a.dest/'ct.csv',rows)
    trials='AB' if a.first_two else 'ABCDE'
    direct=[r for trial in trials for r in intervention(w,trial)]
    save(a.dest/'direct.csv',direct)
    for key in DIRECT:
        group=[r for r in direct if r['method']==key]
        print(key,'mean, failed, bad, repaired, damaged, connected area',
              round(mean(float(r['score']) for r in group),4),
              *(sum(int(r[k]) for r in group) for k in ('failed','bad','repaired','damaged')),
              round(sum(float(r['connected_mm2']) for r in group),6))
    for r in direct:
        print(*(r[k] for k in ('case','method','score','bad','connected_mm2','repaired','damaged','p95_change_vox','passed')))


if __name__=='__main__':
    main()
