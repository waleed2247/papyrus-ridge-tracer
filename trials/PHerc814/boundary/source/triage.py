"""Second, warning-only rule. Developed on V1. Neither repairs nor approves a patch."""
import numpy as np
from scipy.ndimage import median_filter
from boundary import samples,DEPTH, classify, baseline, inspector_case
from scoring import targets,compare,total,counts

def available(v,n):
    samples(v,n)
    # Every offset has 3/5 actual measurements and the actual centre must exist.
    good=(np.isfinite(v)&(v>0)).sum(-1)
    ok=(good.min(1)>=3)&(v[:,len(DEPTH[n])//2,0]>0)
    tr=np.full(v.shape[:2],np.nan)
    tr[ok]=np.nanmedian(np.where(v[ok]>0,v[ok],np.nan),axis=2)
    return tr,ok

def as_medians(tr):
    # Feed one observed median curve to the original profile classifier.
    return np.broadcast_to(tr[:,:,None],tr.shape+(5,))

def flag(raw):
    tr,ok=available(raw,0)
    core=classify(as_medians(tr))
    sm=median_filter(tr,size=(1,3),mode='nearest')
    d=DEPTH[0]
    drops=np.minimum(sm[:,d<=-30].max(1),sm[:,d>=30].max(1))-np.median(sm[:,abs(d)<=8],axis=1)
    valid=np.array(core['states'])!='UNKNOWN'
    alert=[(s=='DARK' or bool(x>=45)) if b else None for s,x,b in zip(core['states'],drops,valid)]
    return {**core,'alert':alert,'drop':[float(x) if b else None for x,b in zip(drops,valid)],
            'partial':[bool(b and np.isnan(p).any()) for b,p in zip(valid,raw)]}

def objective(check):
    tr,ok=available(check,1)
    return targets(as_medians(tr))

def comparison(pred,raw,check):
    main=objective(check)
    strict=targets(check)
    # Reuse the frozen binary comparator with a local view of the new alert mask.
    v1={**classify(raw),**baseline(raw)}
    v2={**pred,'baseline_weak':v1['baseline_weak'],'baseline_decision':v1['baseline_decision']}
    alerts={**v2,'states':['UNKNOWN' if x is None else ('DARK' if x else 'CLEAR') for x in pred['alert']]}
    full={**alerts,'states':[s if o!='UNKNOWN' else 'UNKNOWN' for s,o in zip(alerts['states'],v1['states'])]}
    return dict(primary={**alerts,**compare(alerts,main)},
        core={**v2,**compare(v2,main)},
        original={**v1,**compare(v1,strict)},
        common={**full,**compare(full,strict)},
        strict_reference={**alerts,**compare(alerts,strict)})

def summarize(recs):
    def summary(field):
        a=total({k:v[field] for k,v in recs.items()})
        return {k:a[k] for k in ('tiles','n','paired_tiles','mean_difference','positive_tiles','dark','mark_n','mark_dark','hold','baseline_hold')}
    results={name:summary(name) for name in ['primary','core','original','common','strict_reference']}
    for name in ['primary','common','strict_reference']:results[name]['alerts']=results[name].pop('dark')
    a=results['primary'];b=results['common'];old=results['original']
    good=lambda x,y:x is not None and x>=y
    ok=bool(a['tiles']>=12 and a['n']>=.90*72*a['tiles'] and a['paired_tiles']>=8
        and good(a['mean_difference'],.2) and a['positive_tiles']>a['paired_tiles']/2
        and good(a['alerts']['precision'],.80) and good(a['alerts']['sensitivity'],.50)
        and b['n']==old['n'] and b['n']>=.60*72*a['tiles']
        and old['dark']['f1'] is not None and good(b['alerts']['f1'],old['dark']['f1']+.05)
        and good(b['alerts']['precision'],.80) and good(b['alerts']['sensitivity'],.50))
    return {**results,'localization_pass':ok,'whole_tile_pass':ok and a['hold']<=a['tiles']*.75}
