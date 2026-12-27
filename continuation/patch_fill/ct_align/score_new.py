"""Score the policy, raw proposals and rim flags. No masked response data."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import json
import sys
import numpy as np

from refine import INSIDE, HERE, ct
from draw_new import hashfile, SCROLLS
from predict_new import receipt,inputs
from evaluate import calc,stats,paired,normals


def centroids(q):
    q=q[1:10,1:10].astype(float)
    a,b,c,d=q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]
    return np.stack([(a+b+c)/3,(a+c+d)/3]).reshape(128,3)


def new_flips(ref,base,change):
    def bad(x):
        return (normals(ref.astype(float))*normals(x.astype(float))).sum(-1)<=0
    return np.count_nonzero(bad(change)&~bad(base),axis=(1,2,3))


def compare(ref,base,change,pitch,ct_counts,idx):
    sel=np.asarray(idx,dtype=bool)
    if not sel.any():return None
    p,q=base[sel],change[sel]
    y=ref[sel]
    old=calc(y,p[:,2:9,2:9],pitch)
    new=calc(y,q[:,2:9,2:9],pitch)
    compare=paired(new[0],old[0])
    compare['new_over100']=int(((new[0]>100)&(old[0]<=100)).sum())
    compare['new_nonpositive_triangles']=int(new_flips(y,p,q).sum())
    compare['dark_before'],compare['dark_after']=map(int,ct_counts[sel].sum(0))
    compare['total_ct_samples']=int(sel.sum())*128
    return dict(base=stats(*old),after=stats(*new),paired=compare)


def evaluate(run,cache):
    locked=json.loads((HERE/'receipt.json').read_text())
    if receipt(run)!=locked or json.loads((run/'receipt.json').read_text())!=locked:
        raise ValueError('predictions differ from published receipt')
    if hashfile(run/'reference.npy')!='35923000a02aec9dde5e066641178eb6c312783c3f003fcec2b0296f3ed93f87':
        raise ValueError('reference file differs from plan')
    a,rows=inputs(run)
    ref,base,aligned=[np.load(run/(name+'.npy'),allow_pickle=False) for name in ('reference','base','aligned')]
    for x in [base,aligned,ref]:
        if not np.array_equal(x[:,~INSIDE],a[:,~INSIDE]) or not np.isfinite(x).all():
            raise ValueError('rim mismatch or nonfinite')
    meta=json.loads((run/'diagnostics.json').read_text())
    warn=np.array([bool(t['rim_flags']) for t in meta])
    allowed=np.array([not t['flags'] for t in meta])
    policy=np.where(allowed[:,None,None,None],aligned,base)
    def sample(i):
        lo,hi=meta[i]['contrast_window']
        cutoff=lo+.28*max(25,hi-lo)
        loc=np.stack([centroids(t[i]) for t in [base,aligned]])
        values=ct.sample(rows[i]['scroll'],loc,cache)
        return (values<cutoff).sum(-1)
    with ThreadPoolExecutor(max_workers=3) as pool:
        counts=np.stack(list(pool.map(sample,range(len(rows)))))
    guarded=counts.copy()
    guarded[~allowed,1]=counts[~allowed,0]
    result={}
    table=[]
    for sc in SCROLLS:
        mask=np.array([r['scroll']==sc for r in rows])
        pitch=ct.PITCH_UM[sc]
        idx=np.flatnonzero(mask)
        err=calc(ref[mask],base[mask,2:9,2:9],pitch)[0]
        err2=calc(ref[mask],aligned[mask,2:9,2:9],pitch)[0]
        for i,x,y in zip(idx,err,err2):
            table.append(dict(**rows[i],base_max_um=x,aligned_max_um=y,
                              rim_flag=int(warn[i]),offered=int(allowed[i]),
                              dark_base=counts[i,0],dark_aligned=counts[i,1]))
        check={}
        for title,sel in [('flagged',warn[mask]),('unflagged',~warn[mask])]:
            check[title]=dict(n=int(sel.sum()),pass38=int((err[sel]<=38).sum()),
                fail38=int((err[sel]>38).sum()),over100=int((err[sel]>100).sum()))
        a1,a2=check['flagged'],check['unflagged']
        check['enriched']=bool(a1['fail38']*a2['n']>a2['fail38']*a1['n']) if a1['n'] and a2['n'] else None
        allsites=compare(ref,base,aligned,pitch,counts,mask)
        offered=compare(ref,base,aligned,pitch,counts,mask&allowed)
        guarded_sites=compare(ref,base,policy,pitch,guarded,mask)
        m=guarded_sites['paired']
        goal=dict(geometry=bool(m['lost']-m['recovered']<=3 and
                 guarded_sites['after']['median']-guarded_sites['base']['median']<=5 and
                 m['new_over100']==0 and m['new_nonpositive_triangles']==0),
                 ct_proxy=m['dark_after']<m['dark_before'],
                 boundary_enrichment=check['enriched'],
                 coverage=bool(2*sum(allowed[mask])>=sum(mask)))
        result[sc]=dict(goals=goal,offered_n=int(allowed[mask].sum()),boundary=check,raw=allsites,
                        policy=guarded_sites,offered=offered)
    (run/'scores.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with (run/'cases.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(table)
    for s,r in result.items():print(s,r['goals'],r['offered_n'])


if __name__=='__main__':
    evaluate(*map(Path,sys.argv[1:]))
