"""Score the three supplementary extensions. Use --global-check after the primary run.

The scorer consumes only completed predictions. It never calls the repair model.
Work is the new_cases.py workspace, UP is the pinned solver checkout, and OUT
is a new directory for scoring or the existing primary output for the check.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
import json
from pathlib import Path
from shutil import copyfile
import sys

import numpy as np

from new_cases import NAMES, ORIGINS, SPEC, arrays_sha
from new_grow import inventory
from score import (ARMS, approved, checked_map, check_source, compare, digest,
                   measure, require, save)
from global_check import project
from verify import inspect, load


def inputs(work,trial,pin):
    name=NAMES[trial]
    path=work/'cases'/name
    info=json.loads((path/'case.json').read_bytes())
    _,row,col=ORIGINS[trial]
    require(info['name']==name and info['case']==SPEC and info['origin']==[row,col]
            and info['spacing_vox']==float(pin['spacing_vox']) and info['pitch_um']==9.362
            and info['known_cells']==12800 and info['target_cells']==102400,
            'wrong supplementary case '+trial)
    seed,k,s=approved(path)
    require(seed.shape==(320,40,3) and k.shape==(424,424)
            and k[52:372,12:52].all() and s[52:372,52:372].all(),
            'different seed layout '+trial)
    with np.load(path/'arrays.npz',allow_pickle=False) as a:
        require(digest(a)==pin['sha256'] and arrays_sha(a['P'][k])==pin['seed_sha256']
                and arrays_sha(a['N'])==pin['normals_sha256'] and a['V'][k|s].all(),
                'reference or seed changed '+trial)
        p=a['P'].astype(float)
        n=a['N'][s].reshape(320,320,3).astype(float)
    gp=work/('gp'+trial)
    report=json.loads((gp/'run/report.json').read_bytes())
    require(not report['growpatch_failed'] and report['solve_cells']==102400
            and 0<float(report['covered'])<=1, 'failed GrowPatch run '+trial)
    meshes={m:load(work/m/(name+'.npz'),seed,k,s) for m in ARMS}
    load(gp/(name+'.npz'),seed,k,s,meshes['growpatch'][1])
    geom=inspect(meshes['smooth'][0],meshes['local'][0])
    geometry=dict(trial=trial,case=name,**geom,xyz_sha256=meshes['local'][1])
    return info,k,s,p,n,meshes,geometry,report['covered']


def evaluate(work,out,trial,pin,prior):
    name=NAMES[trial]
    info,k,s,p,n,meshes,geometry,coverage=inputs(work,trial,pin)
    xyz=p[s].reshape(320,320,3)
    limits=p[k|s].min(0)-100,p[k|s].max(0)+100
    half=info['spacing_vox']/2
    file=name+'.npz'
    # measure() also logs the two published scores for official cases. Here
    # there are none. Use non-numeric placeholders and clear both output cells.
    meta=dict(case=info,methods={'G':dict(score=float('nan'),wrong_sheet=float('nan'))})
    rows,errors,done=[],[],{}
    for m in ARMS:
        mesh,code=meshes[m]
        output=out/m/file
        if prior is None:
            if code in done:
                other,record=done[code]
                copyfile(out/other/file,output)
                row=dict(record,method=m)
            else:
                row=measure((m,name,work/m/file,work/'cases'/name,pin['sha256'],meta,out/m,200))
                row['published_G_score']=row['published_G_wrong_pct']=''
                done[code]=m,row
            require(row['xyz_sha256']==code and row['valid_nodes']==102400,'candidate changed')
            bad=checked_map(output,xyz,half,row)
            rec=dict(trial=trial,**row,coverage_before_placement=coverage)
        else:
            base=prior[trial,m]
            require(base['case']==name and base['xyz_sha256']==code
                    and int(base['valid_nodes'])==102400 and not base['published_G_score']
                    and not base['published_G_wrong_pct'], 'different primary output '+trial)
            before=checked_map(output,xyz,half,base)
            if code not in done:
                q=np.full_like(p,-1.)
                q[k|s]=mesh.reshape(-1,3)
                done[code]=project(q,k|s,xyz,n,half,limits)
            bad,seen,values=done[code]
            with np.load(output,allow_pickle=False) as f:
                changed=int((seen!=f['covered']).sum())
            rec=dict(trial=trial,case=name,method=m,valid_nodes=102400,**values,
                     label_changes=int((before!=bad).sum()),coverage_changes=changed,
                     score_delta=round(values['score']-float(base['score']),2),
                     bad_delta=values['bad']-int(base['bad']),
                     connected_delta_mm2=round(values['connected_mm2']-float(base['connected_mm2']),6))
        rows.append(rec)
        errors.append(bad)
    if prior is None:
        copyfile(out/'local'/file,out/file)
    changed=(meshes['smooth'][0][:,40:]!=meshes['local'][0][:,40:]).any(axis=-1)
    paired,bands,masks=compare(trial,name,*errors,changed)
    require(paired['changed']==geometry['changed'],'change count mismatch')
    for r in rows:
        for key in ('score','failed','connected_mm2'):
            paired[r['method']+'_'+key]=r[key]
    print('verified',trial,'bad',*(r['bad'] for r in rows),flush=True)
    return rows,paired,bands,masks,geometry


def summarize(rows):
    for m in ARMS:
        group=[r for r in rows if r['method']==m]
        require([r['case'] for r in group]==list(NAMES.values()),'missing case')
        def total(key):
            return sum(Decimal(str(r[key])) for r in group)
        rec=dict(method=m,cases=len(group),score=round(total('score')/len(group),6))
        for key in ('valid_nodes','failed','bad','uncovered','distant','connected_mm2'):
            rec[key]=total(key)
        require(rec['valid_nodes']==307200 and rec['bad']==rec['uncovered']+rec['distant'],
                'missing targets')
        yield rec


def main():
    parser=ArgumentParser(description=__doc__)
    for key in ('work','up','out'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--jobs',type=int,choices=(1,2,3),default=1)
    parser.add_argument('--global-check',action='store_true')
    a=parser.parse_args()
    up=a.up.resolve()
    check_source(up)
    pins=inventory(a.work)
    prior=None
    if a.global_check:
        with (a.out/'scores.csv').open(newline='') as f:
            raw=list(csv.DictReader(f))
        prior={(r['trial'],r['method']):r for r in raw}
        require(len(raw)==9 and set(prior)=={(t,m) for t in NAMES for m in ARMS},
                'incomplete primary scores')
    else:
        sys.path.insert(0,str(up))
        import torch
        torch.set_num_threads(1)
        a.out.mkdir()
        for arm in ARMS:
            (a.out/arm).mkdir()
    def run(t):
        return evaluate(a.work,a.out,t,pins[t],prior)
    scores,paired,bands,masks,geometry=[],[],[],{},[]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for rows,pair,parts,mask,audit in pool.map(run,NAMES):
            scores.extend(rows)
            paired.append(pair)
            bands.extend(parts)
            masks[pair['trial']]=mask
            geometry.append(audit)
    totals=list(summarize(scores))
    if a.global_check:
        save(a.out/'global.csv',scores)
        save(a.out/'global-paired.csv',paired)
        save(a.out/'global-summary.csv',totals)
    else:
        for key,data in [('scores',scores),('paired',paired),('summary',totals),
                         ('bands',bands),('geometry',geometry)]:
            save(a.out/(key+'.csv'),data)
        np.savez_compressed(a.out/'masks.npz',**masks)
    for r in totals:
        print(r['method'],r['score'],'bad',r['bad'],'failed',r['failed'],
              'connected mm2',r['connected_mm2'])


if __name__=='__main__':
    main()
