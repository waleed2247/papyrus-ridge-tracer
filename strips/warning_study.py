"""Evaluate a fixed whole-patch fallback. Uses saved maps from patch_study.py."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from fiber_warning import first_rectangle,warning,STEPS
from patch_study import BAND,SIDE,MODES

HERE=Path(__file__).resolve().parent
KEYS=('cube','winding','z0','x0','axis')


def read_scores(path):
    cases=defaultdict(dict)
    with path.open(newline='') as stream:
        for row in csv.DictReader(stream):
            key=tuple(row[k] for k in KEYS)
            if row['method'] in cases[key]:
                raise ValueError('Duplicate score row')
            cases[key][row['method']]=row
    if len(cases)!=97 or any(set(v)!=set(MODES) for v in cases.values()):
        raise ValueError('Expected all 97 paired patches')
    return cases


def check(z,bad,visible,y,row):
    error=abs(z[BAND:]-y[BAND:])
    sustained=np.lib.stride_tricks.sliding_window_view(bad[BAND:],STEPS,axis=0).all(-1).any(0)
    measured=dict(wrong=int(bad.sum()),visible=int(visible.sum()),sustained=int(sustained.sum()),
                  near=int((error<=6).sum()),mae=round(float(error.mean(dtype=float)),6),
                  end=round(float(error[-1].mean()),6))
    if (not np.array_equal(z[:BAND],y[:BAND]) or (bad&~visible).any() or visible[:BAND].any()
            or any(v!=float(row[k]) for k,v in measured.items())):
        raise ValueError('Saved map and benchmark score mismatch')
    return measured


def evaluate(path,estimator,key,expected):
    with np.load(path,allow_pickle=False) as f:
        if tuple(str(f[k]) for k in KEYS)!=key or tuple(f['modes'])!=MODES:
            raise ValueError('Patch metadata mismatch')
        h=f['heights']
        if h.shape!=(len(MODES),SIDE,SIDE):
            raise ValueError('Unexpected shape')
        axis=key[-1]
        # The decision is complete before reading any held-out mesh or score array.
        event=warning(h[0],h[2],axis,band=BAND)
        wrong=f['wrong']
        visible,y=f['visible'],f['target']
    if axis=='x':
        h,wrong=h.transpose(0,2,1),wrong.transpose(0,2,1)
        visible,y=visible.T,y.T
    results=[check(a,b,visible,y,expected[m]) for a,b,m in zip(h,wrong,MODES)]
    ct,ref=results[0],results[2]
    picked=ct if event else ref
    extra=wrong[2,BAND:]&~wrong[0,BAND:]
    saved=wrong[0,BAND:]&~wrong[2,BAND:]
    onset=first_rectangle(extra,width=1)
    first=onset[0]+BAND if onset else None
    rows=np.flatnonzero(extra.any(1))
    d=ref['wrong']-ct['wrong']
    if d!=int(extra.sum())-int(saved.sum()):
        raise ValueError('Paired site mismatch')
    out=dict(estimator=estimator,**dict(zip(KEYS,key)),used=int(expected['refined']['used']),
             visible=ct['visible'],flag=int(bool(event)),
             end_row=event['end_row'] if event else '',column=event['column'] if event else '',
             first_extra_row=int(rows[0])+BAND if len(rows) else '',
             first_sustained_extra_end=first if onset else '',
             completion_lag=event['end_row']-first if event and onset else '',
             extra_sites=int(extra.sum()),saved_sites=int(saved.sum()),delta_wrong=d,
             absolute_delta=abs(d),delta_mae=round(ref['mae']-ct['mae'],6))
    for tag,r in [('ct',ct),('refined',ref),('fallback',picked)]:
        for metric in ('wrong','sustained','mae','near','end'):
            out[tag+'_'+metric]=r[metric]
    return out


def summarize(rows):
    out=dict(n=len(rows),visible=sum(r['visible'] for r in rows),
             used=sum(r['used']>0 for r in rows),flagged=sum(r['flag'] for r in rows))
    for attr,sign,flag in [('avoided',1,1),('missed',1,0),('lost',-1,1),('kept',-1,0)]:
        events=[abs(r['delta_wrong']) for r in rows if r['flag']==flag and r['delta_wrong']*sign>0]
        out[attr+'_tasks']=len(events)
        out[attr+'_sites']=sum(events)
        out[attr+'_max']=max(events,default=0)
    out['tied']=sum(r['delta_wrong']==0 for r in rows)
    out['tied_flagged']=sum(r['delta_wrong']==0 and r['flag'] for r in rows)
    for method in ('ct','refined','fallback'):
        for k in ('wrong','sustained','mae','near','end'):
            v=sum(r[method+'_'+k] for r in rows)
            out[method+'_'+k]=round(v/len(rows),6) if k in ('mae','end') else v
        out[method+'_pct']=round(100*out[method+'_wrong']/out['visible'],5)
    if out['fallback_wrong']-out['refined_wrong']!=out['lost_sites']-out['avoided_sites']:
        raise ValueError('Unreconciled site change')
    out['events']=sum(r['first_sustained_extra_end']!='' for r in rows)
    lags=[r['completion_lag'] for r in rows if r['completion_lag']!='']
    out.update(paired=len(lags),earlier=sum(x<0 for x in lags),same=sum(x==0 for x in lags),
               later=sum(x>0 for x in lags),median_lag=float(np.median(lags)) if lags else '')
    return out


def write(path,rows):
    with path.open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(base,wide,out):
    all_rows,counts=[],[]
    for estimator,folder,filename in [('base',base,'patches.csv'),('wide',wide,'wide.csv')]:
        scores=read_scores(HERE/filename)
        rows=[]
        for key,expected in sorted(scores.items()):
            cube,winding,z,x,axis=key
            path=folder/f'{cube}_w{int(winding):03d}_z{int(z):03d}_x{int(x):03d}_{axis}.npz'
            rows.append(evaluate(path,estimator,key,expected))
        all_rows.extend(rows)
        for group in ('all','cube','axis'):
            for value in sorted({r.get(group,'all') for r in rows}):
                subset=[r for r in rows if r.get(group,'all')==value]
                counts.append(dict(estimator=estimator,group=group,value=value,**summarize(subset)))
    if [tuple(r[k] for k in KEYS) for r in all_rows[:97]]!=[tuple(r[k] for k in KEYS) for r in all_rows[97:]]:
        raise ValueError('Estimator cohorts differ')
    out.mkdir(exist_ok=False,parents=True)
    write(out/'warning_cases.csv',all_rows)
    write(out/'warning_results.csv',counts)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('base','wide','out'):
        parser.add_argument(arg,type=Path)
    run(**vars(parser.parse_args()))
