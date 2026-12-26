"""Check all three arms by exhaustive nearest-triangle projection.

Run after score.py. The output directory is its existing directory. The global
test uses the same tolerance and targets but does not use the upstream nearest
node approximation. It writes separate tables and never replaces the primary.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path

import numpy as np

from score import (ARMS, TRIALS, approved, checked_map, compare, digest, index,
                   load_fit, metrics, paths, require, save, summarize)
from crop_check import global_errors, norm
from generate_cases import __file__ as SOURCE
from audit import rows as published_rows


def project(q, valid, points, normals, half, limits):
    lo,hi=limits
    inside=valid & ((q>=lo) & (q<=hi)).all(-1)
    depth,seen=global_errors(q,inside,points,normals)
    bad,values=metrics(points,depth,seen,half)
    return bad,seen,values


def audit(work,candidate,out,trial,pins,table,prior,expected):
    name=TRIALS[trial]
    tag,dirs=paths(work,trial)
    case=work/'cases'/name
    file=name+'.npz'
    seed,k,s=approved(case)
    half=json.loads((case/'case.json').read_text())['spacing_vox']/2
    require(half==expected[name], 'changed winding spacing '+trial)
    with np.load(case/'arrays.npz',allow_pickle=False) as f:
        require(seed.shape==(320,40,3) and f['V'][k|s].all()
                and digest(f)==pins['cases'][name], 'reference mismatch '+trial)
        p=f['P'].astype(float)
        n=f['N'][s].astype(float).reshape(320,320,3)
    require(np.isfinite(n).all() and abs(norm(n)-1).max()<=1e-6 and half>2, 'invalid frame')
    xyz=p[s].reshape(320,320,3)
    limits=p[k|s].min(0)-100,p[k|s].max(0)+100
    rows=[]
    errors=[]
    for method,folder in zip(ARMS,(dirs[0],dirs[2],candidate),strict=True):
        registered,sha=load_fit(folder/file,k,s,seed)
        row=table[trial,method]
        require(row['case']==name and row['xyz_sha256']==sha and int(row['valid_nodes'])==102400,
                'expected identical registered geometry')
        if method=='smooth':
            smooth=registered
        grid=np.full(p.shape,-1.,dtype=float)
        grid[k]=seed.reshape(-1,3)
        grid[s]=registered.reshape(-1,3)
        bad,covered,values=project(grid,k|s,xyz,n,half,limits)
        errors.append(bad)
        upstream=(out if method=='local' else work/(tag+method))/file
        before=checked_map(upstream,xyz,half,row)
        with np.load(upstream,allow_pickle=False) as f:
            changed=int((covered!=f['covered']).sum())
        record=dict(trial=trial,case=name,method=method,valid_nodes=102400,**values,
                    label_changes=int((before!=bad).sum()),coverage_changes=changed,
                    score_delta=round(values['score']-float(row['score']),2),
                    bad_delta=values['bad']-int(row['bad']),
                    connected_delta_mm2=round(values['connected_mm2']-float(row['connected_mm2']),6))
        if method!='local':
            published=prior[name,method]
            for key,val in values.items():
                require(val==float(published['global_'+key]),('different global control',trial,method,key))
            require(record['label_changes']==int(published['global_bad_changes'])
                    and changed==int(published['global_coverage_changes']), 'global control mask')
        rows.append(record)
    paired,_,_=compare(trial,name,*errors,(registered!=smooth).any(axis=-1))
    return rows,paired


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('work','candidate','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--jobs',type=int,choices=range(1,6),default=1)
    a=p.parse_args()
    with (a.out/'scores.csv').open(newline='') as f:
        data=list(csv.DictReader(f))
    table={(r['trial'],r['method']):r for r in data}
    require(len(data)==15 and set(table)=={(t,m) for t in TRIALS for m in ARMS},
            'incomplete upstream table')
    prior=index('direct-check.csv',('growpatch','snap','smooth'))
    direct=index('direct.csv',('growpatch','snap','smooth'))
    for (t,m),row in table.items():
        if m!='local':
            require(row['xyz_sha256']==direct[TRIALS[t],m]['xyz_sha256'], 'unrecognized baseline')
    expected={r['case']:float(r['half_spacing_vox']) for r in published_rows('transport-check.csv')}
    pins=json.loads(Path(SOURCE).with_name('benchmark_pins.json').read_bytes())
    rows,paired=[],[]
    def run(trial):
        return audit(a.work,a.candidate,a.out,trial,pins,table,prior,expected)
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for rec,pair in pool.map(run,TRIALS):
            rows.extend(rec)
            paired.append(pair)
            print(pair['trial'], 'different labels', *(r['label_changes'] for r in rec), flush=True)
    totals=list(summarize(rows))
    save(a.out/'global.csv',rows)
    save(a.out/'global-paired.csv',paired)
    save(a.out/'global-summary.csv',totals)
    for r in totals:
        print(r['method'], 'mean', r['score'], 'bad',r['bad'], 'failures',r['failed'],
              'connected mm2', r['connected_mm2'])


if __name__=='__main__':
    main()
