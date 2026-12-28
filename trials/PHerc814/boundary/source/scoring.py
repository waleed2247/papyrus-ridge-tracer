"""Fixed corroboration metric on a separate acquisition. Never used by the tool."""
import numpy as np
from scipy.ndimage import median_filter
from boundary import DEPTH,samples,MARKS

def targets(check):
    valid,v=samples(check,1)
    z=median_filter(np.median(v,axis=-1),size=(1,5),mode='nearest')
    d=DEPTH[1]
    center=np.median(z[:,abs(d)<=6],axis=1)
    weak=np.minimum(z[:,d<=-30].max(1),z[:,d>=30].max(1))>=center+40
    return [bool(t) if ok else None for t,ok in zip(weak,valid)]

def counts(flags,pos):
    return {k:int(((flags==b)&(pos==t)).sum()) for k,b,t in
            [('tp',1,1),('fp',1,0),('fn',0,1),('tn',0,0)]}
def compare(pred,target):
    valid=np.array([s!='UNKNOWN' and t is not None for s,t in zip(pred['states'],target)])
    actual=np.array(target,bool)[valid]
    new=np.array(pred['states'])[valid]=='DARK'
    old=np.array(pred['baseline_weak'],bool)[valid]
    diff=float(actual[new].mean()-actual[~new].mean()) if new.any() and (~new).any() else None
    return dict(n=int(valid.sum()),dark=counts(new,actual),baseline=counts(old,actual),
        difference=diff,mark_n=int((valid&MARKS).sum()),
        mark_dark=counts(new[MARKS[valid]],actual[MARKS[valid]]),target=target)

def total(records):
    cases=list(records.values())
    def pooled(field):
        out={k:sum(v[field][k] for v in cases) for k in ['tp','fp','fn','tn']}
        tp,fp,fn,tn=out.values()
        div=lambda a,b:a/b if b else None
        out.update(precision=div(tp,tp+fp),sensitivity=div(tp,tp+fn),other_rate=div(fn,fn+tn),
                   f1=div(2*tp,2*tp+fp+fn))
        return out
    ds=[v['difference'] for v in cases if v['difference'] is not None]
    n=sum(v['n'] for v in cases)
    mean=float(np.mean(ds)) if ds else None
    out=dict(tiles=len(cases),n=n,paired_tiles=len(ds),mean_difference=mean,
             positive_tiles=sum(z>0 for z in ds),dark=pooled('dark'),baseline=pooled('baseline'),
             mark_dark=pooled('mark_dark'),mark_n=sum(v['mark_n'] for v in cases),
             hold=sum(v['decision']=='HOLD' for v in cases),
             baseline_hold=sum(v['baseline_decision']=='HOLD' for v in cases))
    d=out['dark']
    out['corroboration_pass']=bool(len(cases)>=12 and n>=.90*72*len(cases)
        and len(ds)>=8 and mean>=.20 and out['positive_tiles']>len(ds)/2
        and d['precision']>=.60 and d['sensitivity'] is not None and d['sensitivity']>=.40)
    out['improvement_pass']=bool(out['corroboration_pass'] and out['baseline']['f1'] is not None
        and d['f1']>=out['baseline']['f1']+.05 and out['hold']<=len(cases)*.75)
    return out
