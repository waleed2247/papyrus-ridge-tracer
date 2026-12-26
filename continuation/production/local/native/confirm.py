"""Native M7-only transfer. Four separate steps on 88 previously studied windows."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from score_native import TRANSFER,records,require,register,pair
from prepare332 import FRAME,PITCH,layout,digest,references,check_inputs,upstream,save
from score332 import read_surface,truth,measure
from audit332 import CASES_SHA

GROUPS={
    'g':(24,'6258d8184225d92d19d33a5df705cb89671691988ad469042d1027b55931951f'),
    'n':(32,'9411625084c1125d03070baabbd6388d15f4593a6af68d43c2630bff7751e7fa'),
    'l':(32,'54ad3b99c1794788288d9436eedd0645d9ac74a0af2c3c043c34c9e380d172f0')}
N=88


def inventory(work):
    result=[]
    for cohort,(count,pin) in GROUPS.items():
        path=work/cohort/'manifest.csv'
        require(sha256(path.read_bytes()).hexdigest()==pin,'different manifest '+cohort)
        rows=records(path)
        require(len(rows)==count,'wrong manifest size')
        for r in rows:
            result.append(dict(case=r['case'],cohort=cohort,source=r['source'],
                               reference_sha256=r['digest']))
    require(len(result)==len({r['case'] for r in result})==
            len({r['reference_sha256'] for r in result})==N,'repeated case')
    return result


def reference(work,row):
    with np.load(work/row['cohort']/row['case']/'arrays.npz',allow_pickle=False) as f:
        q=f['P']
        k=np.tile(np.arange(80)<40,(40,1))
        for key,want in [('K',k),('S',~k),('V',np.ones_like(k))]:
            require(f[key].dtype==bool and np.array_equal(f[key],want),'wrong '+key)
    require(q.shape==(40,80,3) and q.dtype==np.dtype('<f4') and np.isfinite(q).all()
            and (q>0).all() and digest(q)==row['reference_sha256'],'different reference')
    return q


def controls(work):
    path=TRANSFER/'cases.csv'
    require(sha256(path.read_bytes()).hexdigest()==CASES_SHA,'published control manifest')
    cases=list(references(work))
    require([r for r,_ in cases]==records(path) and len(cases)==53,'prior cases')
    return ({r['source'] for r,_ in cases},
            cKDTree(np.vstack([p.reshape(-1,3) for _,p in cases])))


def build(work,out,bench,rows):
    old,tree=controls(work)
    k,s=layout()
    out.mkdir()
    details=[]
    for r in rows:
        p=reference(work,r)
        d=tree.query(p.reshape(-1,3))[0].reshape(40,80)
        near=d<2*47.46/PITCH
        details.append(dict(**r,seed_sha256=digest(p[:,:40]),prior_source=int(r['source'] in old),
            exact_prior_vertices=int((d==0).sum()),within_two_steps=int(near.sum()),
            target_within_two_steps=int(near[:,40:].sum()),nearest_vox=round(float(d.min()),9)))
        seed=np.full(k.shape+(3,),-1,dtype='<f4')
        seed[k]=p[:,:40].reshape(-1,3)
        folder=out/r['case']
        folder.mkdir()
        np.savez_compressed(folder/'arrays.npz',P=seed,V=k,K=k,S=s)
        bench.user_inputs(folder,dict(pitch_um=PITCH),folder/'run')
        check_inputs(folder/'run',p)
    save(out/'cases.csv',details)
    print('Prepared',len(details),'windows,',len({r['source'] for r in details}),'sources,',
          sum(r['within_two_steps'] for r in details),'vertices near previous windows',flush=True)


def raw_status(run):
    r=json.loads((run/'report.json').read_bytes())
    require(r['known_cells']==1600 and r['solve_cells']==1600 and 0<=r['covered']<=1,
            'GrowPatch coverage')
    return r, bool(r['growpatch_failed'] or r['covered']==0)


def grow(out,rows,app,normal,m7,jobs):
    from surfnet.infer.grow import grow_sheet
    from surfnet.common import tifxyz
    meta=json.loads((normal/'metadata.json').read_bytes())
    require((meta['grid-step'],meta['input-level'],meta['spiral-step'])==(64,0,20)
            and app.is_file() and (m7/'.zattrs').is_file(),'VC3D assets')
    k,s=layout()
    for row in rows:
        run=out/row['case']/'run'
        if set(p.name for p in run.iterdir())!={'known.png','area.png','sheet'}:
            raise FileExistsError('expected fresh inputs in '+str(run))
    def one(row):
        name=row['case']
        u=out/name/'run'
        p,v,_=tifxyz.read(u/'sheet')
        require(np.array_equal(v,k) and digest(p[k])==row['seed_sha256'],'different seed')
        check_inputs(u,p[FRAME])
        grow_sheet(str(u/'sheet'),str(u/'known.png'),str(u/'area.png'),str(m7),
                   str(normal),PITCH,str(app),str(u),threads=1,log=lambda _:None)
        log=(u/'growpatch.log').read_text().lower()
        if any(x in log for x in ('normal-grid fetch failed','ignoring unreadable',
                'failed to fetch','failed to read chunk','failed to load grid','[error]')):
            raise ValueError('input error for '+name+' (inspect log)')
        rep,failed=raw_status(u)
        if not failed:
            require('loaded normal grid level 0' in log and 'voxelsize: 9.596' in log,
                    'unconfirmed registration '+name)
            read_surface(u/'surface',p[FRAME])
        print(name,rep['covered'],rep['seconds'],rep['growpatch_failed'],flush=True)
        return dict(case=name,coverage=rep['covered'],failed=int(failed),seconds=rep['seconds'])
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        runs=list(pool.map(one,rows))
    save(out/'runs.csv',runs)


def apply(out,rows,m7,download,pins):
    from simple import run
    dest=out/'edits'
    dest.mkdir()
    applied=[]
    for row in rows:
        name=row['case']
        root=out/name/'run'
        rep,failed=raw_status(root)
        status,changed='gp_failed',0
        if not failed:
            audit=run(root/'growpatch',dest/name,'332','left',None,m7/'0',download,pins)
            require(not audit['ct'] and audit['different_from_smooth']==0 and
                    audit['smooth_sha256']==audit['candidate_sha256'],'non-M7 edit')
            changed=audit['changed']
            status=audit['status']
        applied.append(dict(case=name,status=status,changed=changed,coverage=rep['covered']))
        print(name,status,changed,flush=True)
    save(out/'applied.csv',applied)


def summarize(group,rows):
    part=[r for r in rows if group=='all' or r['cohort']==group]
    n=len(part)
    require(n==(N if group=='all' else GROUPS[group][0]),'cohort size')
    def total(key):
        return sum(Decimal(str(r[key])) for r in part)
    result=dict(cohort=group,cases=n,targets=n*1600,gp_failed=total('gp_failed'),
        no_change=sum(not r['native_changed'] for r in part),
        native_changed=total('native_changed'),registered_changed=total('registered_changed'),
        bridged=total('bridged'))
    for prefix in ('baseline_','local_'):
        result[prefix+'score']=round(total(prefix+'score')/n,6)
        for key in ('bad','uncovered','distant','failed','connected_mm2'):
            result[prefix+key]=total(prefix+key)
    for key in ('fixed','damaged','net_fixed','delta_mm2'):
        result[key]=total(key)
    result['delta_score']=round(total('delta_score')/n,6)
    for label,key in [('score','delta_score'),('error','net_fixed'),('area','delta_mm2')]:
        for suffix,sign in [('wins',1),('ties',0),('losses',-1)]:
            result[label+'_'+suffix]=sum(int(np.sign(r[key]))==sign for r in part)
    result['rescued']=sum(r['baseline_failed']>r['local_failed'] for r in part)
    result['newly_failed']=sum(r['baseline_failed']<r['local_failed'] for r in part)
    result['passed']=int(not result['gp_failed'] and result['net_fixed']>0 and
                         total('delta_score')>0 and result['delta_mm2']>0 and not result['newly_failed'])
    return result


def score(work,out,rows):
    dest=out/'results'
    if dest.exists():
        raise FileExistsError(dest)
    pairs,counts,masks,registration=[],[],{},[]
    for r,edit in zip(rows,records(out/'applied.csv'),strict=True):
        name=r['case']
        p=reference(work,r)
        run=out/name/'run'
        proposal=out/'edits'/name
        check_inputs(run,p)
        rep,failed=raw_status(run)
        require(edit['case']==name and float(edit['coverage'])==rep['covered'],'wrong audit')
        if failed:
            require(edit['status']=='gp_failed' and not proposal.exists(),'unexpected edit')
            base=local=None
            changed=moved=0
            bridged=1600
        else:
            base=read_surface(run/'surface',p)
            local,report=register(run,proposal,base,rep['covered'])
            changed,moved,bridged=(report[k] for k in ('native_changed','registered_changed','local_bridged'))
            registration.append(dict(case=name,**report))
        require(changed==int(edit['changed']),'changed count')
        ref=truth(p)
        before,b=measure(ref,base)
        after,a=measure(ref,local) if moved else (before,b)
        header=dict(case=name,cohort=r['cohort'],status=edit['status'],gp_failed=int(failed),
                    coverage=rep['covered'],bridged=bridged,native_changed=changed,registered_changed=moved)
        pairs.append(pair(header,'growpatch',before,after,b,a))
        for method,data in [('growpatch',before),('native_smooth',after)]:
            counts.append(dict(**header,method=method,**data))
        masks[name]=np.stack([b,a])
    summary=[summarize(group,pairs) for group in (*GROUPS,'all')]
    dest.mkdir()
    save(dest/'summary.csv',summary)
    save(dest/'paired.csv',pairs)
    save(dest/'counts.csv',counts)
    if registration:
        save(dest/'registration.csv',registration)
    # Per case two 40×40 maps ordered GrowPatch, native smooth.
    # Codes 0 passing, 1 distant, 2 uncovered.
    np.savez_compressed(dest/'masks.npz',**masks)
    for row in summary:
        print(row['cohort'],'mean change',row['delta_score'],'net fixed',row['net_fixed'],
              'delta mm2',row['delta_mm2'],'new failures',row['newly_failed'])


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--step',required=True,choices=['build','grow','apply','score'])
    for opt in ('work','up','out','app','normal','m7','pins'):
        p.add_argument('--'+opt,type=Path,required=opt in ('work','up','out'))
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--download',action='store_true')
    a=p.parse_args()
    if a.step=='grow' and (not a.app or not a.normal or not a.m7 or a.jobs<1):
        p.error('grow requires --app, --normal, --m7 and positive jobs')
    if a.step=='apply' and not a.m7:
        p.error('apply requires --m7 pointing to the Zarr root')
    work,out=a.work.resolve(),a.out.resolve()
    rows=inventory(work)
    bench=upstream(a.up)
    import torch
    torch.set_num_threads(1)
    if a.step=='build':
        build(work,out,bench,rows)
        return
    cases=records(out/'cases.csv')
    require([{key:r[key] for key in rows[0]} for r in cases]==rows,'different case list')
    if a.step=='grow':
        grow(out,cases,a.app.absolute(),a.normal.resolve(),a.m7.resolve(),a.jobs)
    elif a.step=='apply':
        apply(out,cases,a.m7.resolve(),a.download,json.loads(a.pins.read_bytes()) if a.pins else None)
    else:
        score(work,out,cases)


if __name__=='__main__':
    main()
