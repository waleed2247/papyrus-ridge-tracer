"""Post hoc evaluation. The measurement and card scripts never load benchmark scores."""
import argparse
import csv
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from cards import load,card,save

HERE=Path(__file__).resolve().parent
METHODS=['local6','seed6','local3','local9','presence','completeness','length','onesheet']


def risk(r,method):
    if method=='length':
        return r['size']
    if method=='onesheet':
        return 2. if r['decision']=='refused' else 1-r['kept']/r['quads']
    return 1-r['valid' if method=='completeness' else method]/r['requested']


def assess(data,group,method,k):
    score=np.array([risk(r,method) for r in data])
    bad=np.array([r['failure'] for r in data],bool)
    wrong=np.array([r['wrong']/r['requested'] for r in data])
    threshold=sorted(score,reverse=True)[k-1]
    above=score>threshold
    tied=score==threshold
    caught=bad[above].sum()+(k-above.sum())*bad[tied].mean()
    delta=score[bad,None]-score[~bad][None,:]
    auc=((delta>0)+.5*(delta==0)).mean()
    rho=spearmanr(score,wrong).statistic if len(set(score))>1 else None
    return dict(group=group,method=method,n=len(data),failures=int(bad.sum()),budget=k,
                expected_caught=round(float(caught),6),auc=round(float(auc),6),
                spearman=round(float(rho),6) if rho is not None else '')


def paired(v,support,bad):
    # Match sites within each case and each growth column. Weight the two
    # error fractions by the smaller count, with fractional expected errors.
    yes=v&support
    no=v&~support
    a,b=yes.sum(0),no.sum(0)
    aa,bb=(bad&yes).sum(0),(bad&no).sum(0)
    n=np.minimum(a,b)
    ya=float((n*aa/np.maximum(a,1)).sum())
    nb=float((n*bb/np.maximum(b,1)).sum())
    return dict(near=int(a.sum()),near_wrong=int(aa.sum()),far=int(b.sum()),far_wrong=int(bb.sum()),
                pairs=int(n.sum()),weighted_near_wrong=round(ya,8),weighted_far_wrong=round(nb,8),
                difference_pp=round(100*(nb-ya)/n.sum(),6) if n.sum() else '')


def run(maps,errors,out):
    with (HERE.parents[1]/'onesheet.csv').open() as f:
        ref={r['case']:r for r in csv.DictReader(f)}
    if len(ref)!=28 or {p.stem for p in maps.glob('*.npz')}!=set(ref):
        raise ValueError('expected all 28 extensions')
    records=[]
    cells=[]
    unique={}
    for name,row in sorted(ref.items()):
        p=maps/(name+'.npz')
        data=card(p)
        v,presence,l,s,usable,digest=load(p)
        bad=np.load(errors/(name+'.npy'),allow_pickle=False)
        if bad.dtype!=bool or bad.shape!=v.shape or len(v)!=int(row['size']):
            raise ValueError(name)
        if abs(bad.mean()*100-float(row['wrong_pct']))>.005001:
            raise ValueError('inconsistent official error '+name)
        width=int(name.split('_k')[-1].split('_')[0])
        data.update(wrong=int(bad.sum()),failure=int(row['failed']),decision=row['decision'],
                    kept=int(row['kept'] or 0),quads=int(row['quads']),width=width)
        records.append(data)
        if digest not in unique or width<unique[digest]['width']:
            unique[digest]=data
        for m,sel in [('local6',l<=36),('seed6',s<=36),('local3',l<=9),('local9',l<=81),('presence',presence)]:
            cells.append(dict(case=name,method=m,**paired(v,sel,bad)))
    if len(unique)!=24:
        raise ValueError('distinct proposal count changed')
    rank=[]
    for group,subset,budget in [('all',records,7),('unique',list(unique.values()),6),
                                ('short',[r for r in records if r['size']==40],3),
                                ('omit_fill',[r for r in records if r['case']!='0139_w058__07_extend_side_k40_s320__L0'],7),
                                ('retained',[r for r in records if r['decision']=='pass'],2)]:
        rank.extend(assess(subset,group,m,budget) for m in METHODS)
    for r in records:
        r['unique_representative']=int(r==unique[r['geometry_sha256']])
    out.mkdir(parents=True,exist_ok=False)
    save(rank,out/'ranking.csv')
    save(records,out/'audit.csv')
    save(cells,out/'within.csv')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('maps','errors','out'):
        cli.add_argument(key,type=Path)
    run(**vars(cli.parse_args()))
