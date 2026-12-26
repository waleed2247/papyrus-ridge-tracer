"""Re-register two native TIFXYZ grids on each pinned PHerc. 332 extension.

Run after writing all candidates. Use the transfer replay's reference workspace,
solver checkout and original 53 pairs. Only the masked input sheet sets the
transform. The untouched native projection must reproduce the published
registered baseline exactly before any edited surface receives a score.
"""
from argparse import ArgumentParser
from decimal import Decimal
import json
from pathlib import Path
import sys

import numpy as np
import tifffile

TRANSFER=Path(__file__).resolve().parents[2]/'transfer'
sys.path.insert(0,str(TRANSFER))
from prepare332 import FRAME, digest, layout, references, save, upstream
from score332 import load_pair, measure, truth
from audit332 import GROUPS, records, require, review

ARMS=('growpatch','smooth','local')


def native(path):
    meta=json.loads((path/'meta.json').read_bytes())
    axes=[tifffile.imread(path/(k+'.tif')) for k in 'xyz']
    require(all(a.ndim==2 and a.dtype==np.float32 for a in axes),'native TIFF type')
    xyz=np.stack(axes,-1).astype(float)
    valid=(xyz>0).all(-1)
    offset=np.asarray(meta.get('grid_offset',[0,0]))
    scale=np.asarray(meta.get('scale',[]))
    require(np.isfinite(xyz).all() and valid.any() and
            offset.shape==(2,) and np.isfinite(offset).all()
            and (offset==np.rint(offset)).all() and scale.shape==(2,)
            and np.isfinite(scale).all() and (scale>0).all(),'native metadata')
    return xyz,valid,tuple(map(int,offset)),scale,meta


def register(run,pred,expected,coverage,arm="candidate"):
    """The reference target is never used to construct the projection."""
    from surfnet.common import tifxyz
    from surfnet.infer.grow import STEP, grid_steps, place
    k,s=layout()
    sheet,valid,_=tifxyz.read(run/'sheet')
    require(np.array_equal(valid,k) and (sheet[~k]==-1).all(),'unmasked sheet')
    # Both axes have edges in the approved strip, so the fallback grid in
    # grow.write_seed is unnecessary. No placeholder growth enters this metric.
    dr,dc=grid_steps(sheet,k,k)
    require(np.isfinite([dr,dc]).all() and min(dr,dc)>0,'seed spacing')
    steps=(STEP/dr,STEP/dc)
    origin=tuple(float(x.min()) % h for x,h in zip(np.nonzero(k),steps,strict=True))
    raw,v,offset,scale,meta=native(run/'growpatch')
    new,u,shift,other,attrs=native(pred/arm)
    require(np.array_equal(v,u) and shift==offset and np.array_equal(other,scale),
            'different native footprint, offset or scale')
    for tag in ('volume','level'):
        if tag in attrs and tag in meta:
            require(str(attrs[tag])==str(meta[tag]),'different '+tag)
    changed=v & (new!=raw).any(-1)
    audit=json.loads((pred/'audit.json').read_bytes())
    require(type(audit['changed']) is int and (arm!='candidate' or int(changed.sum())==audit['changed']),
            'different native change count')
    _,seed,_=tifxyz.read(run/'seed')
    i,j=np.nonzero(seed)
    i,j=i+offset[0],j+offset[1]
    inside=(i>=0)&(i<v.shape[0])&(j>=0)&(j<v.shape[1])
    require(not changed[i[inside],j[inside]].any(),'edited native seed')
    def project(q):
        d,cov=place(sheet,k,s,q,v,steps,origin,offset)
        require(np.array_equal(d[k],sheet[k]) and np.isfinite(d[k|s]).all()
                and (d[k|s]>0).all() and not (cov & ~s).any(),'invalid placement')
        # Match the wrapper's float32 TIFXYZ write and subsequent read.
        return d[FRAME].astype('<f4').astype(float),cov
    base,b=project(raw)
    require(np.array_equal(base,expected) and round(float(b[s].mean()),4)==coverage,
            'unmatched baseline coordinates or coverage')
    edit,a=project(new)
    require(np.array_equal(a,b),'changed pre-bridge coverage')
    report=dict(native_valid=int(v.sum()), native_changed=int(changed.sum()),
                native_seed_in_frame=int(inside.sum()), native_seed_total=int(seed.sum()),
                native_raw_sha256=digest(raw), native_local_sha256=digest(new),
                registered_changed=int((edit!=base).any(-1).sum()),
                raw_covered=int(b.sum()), local_covered=int(a.sum()),
                raw_bridged=int((s&~b).sum()), local_bridged=int((s&~a).sum()),
                registered_raw_sha256=digest(base), registered_local_sha256=digest(edit))
    return edit,report


def pair(header,comparison,control,candidate,b,a):
    fixed=int(((b!=0)&(a==0)).sum())
    damaged=int(((b==0)&(a!=0)).sum())
    require(fixed-damaged==control['bad']-candidate['bad'],'net errors')
    row=dict(**header,against=comparison,fixed=fixed,damaged=damaged,net_fixed=fixed-damaged)
    for key in ('score','bad','distant','uncovered','failed','connected_mm2'):
        row['baseline_'+key]=control[key]
        row['local_'+key]=candidate[key]
    row['delta_score']=round(candidate['score']-control['score'],2)
    row['delta_mm2']=round(candidate['connected_mm2']-control['connected_mm2'],9)
    return row


def summarize(group,comparison,rows):
    n=len(rows)
    require(n==GROUPS[group] and len({r['case'] for r in rows})==n,'cohort')
    def total(key):
        return sum(Decimal(str(r[key])) for r in rows)
    out=dict(cohort=group,against=comparison,cases=n,targets=n*1600,
             native_changed=total('native_changed'),registered_changed=total('registered_changed'),
             bridged=total('bridged'))
    for prefix in ('baseline_','local_'):
        out[prefix+'score']=round(total(prefix+'score')/n,6)
        for key in ('bad','distant','uncovered','failed','connected_mm2'):
            out[prefix+key]=total(prefix+key)
    for key in ('fixed','damaged','net_fixed','delta_mm2'):
        out[key]=total(key)
    out['delta_score']=round(total('delta_score')/n,6)
    for label,key in [('score','delta_score'),('error','net_fixed'),('area','delta_mm2')]:
        for suffix,sign in [('wins',1),('ties',0),('losses',-1)]:
            out[label+'_'+suffix]=sum(int(np.sign(r[key]))==sign for r in rows)
    out['rescued']=sum(r['baseline_failed']>r['local_failed'] for r in rows)
    out['newly_failed']=sum(r['baseline_failed']<r['local_failed'] for r in rows)
    return out


def score(work,up,pairs,pred,results,arm="candidate"):
    if results.exists():
        raise FileExistsError(results)
    upstream(up)
    import torch
    torch.set_num_threads(1)
    review(TRANSFER)
    cases=list(references(work))
    require([info for info,_ in cases]==records(TRANSFER/'cases.csv')==records(pairs/'cases.csv'),
            'different case inventory')
    original={(r['case'],r['method']):r for r in records(TRANSFER/'counts.csv')}
    paired,counts,registrations,labels=[],[],[],{}
    for info,p in cases:
        name=info['case']
        status,coverage,base,smooth,_=load_pair(pairs/name,p)
        require(status=='ok' and coverage>0,name+' missing baseline')
        local,report=register(pairs/name/'run',pred/name,base,coverage,arm)
        ref=truth(p)
        rows,masks={},{}
        header=dict(case=name,cohort=info['cohort'])
        registrations.append(dict(**header,**report))
        for method,q in zip(ARMS,(base,smooth,local),strict=True):
            data,mask=measure(ref,q)
            if method!='local':
                old=original[name,method]
                require(all(str(v)==old[k] for k,v in data.items()),name+' '+method+' score or XYZ')
            rows[method],masks[method]=data,mask
            counts.append(dict(**header,method=method,**data))
        header.update(native_changed=report['native_changed'],registered_changed=report['registered_changed'],
                      bridged=report['local_bridged'])
        for key in ARMS[:-1]:
            paired.append(pair(header,key,rows[key],rows['local'],masks[key],masks['local']))
        labels[name]=np.stack([masks[m] for m in ARMS])
    summary=[]
    for group in GROUPS:
        for key in ARMS[:-1]:
            group_rows=[r for r in paired if r['cohort'].startswith(group) and r['against']==key]
            rec=summarize(group,key,group_rows)
            summary.append(rec)
            print(group,'vs',key,'score change',rec['delta_score'],'net fixed',rec['net_fixed'],
                  'area change',rec['delta_mm2'],'new failures',rec['newly_failed'])
    results.mkdir()
    for key,table in [('counts',counts),('paired',paired),('registration',registrations),('summary',summary)]:
        save(results/(key+'.csv'),table)
    # Geometry labels ordered growpatch, smooth, local. 0 pass, 1 distant, 2 uncovered.
    np.savez_compressed(results/'masks.npz',**labels)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('work','up','pairs','pred','results'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--arm',choices=('candidate','smooth'),default='candidate')
    args=cli.parse_args()
    score(args.work,args.up,args.pairs,args.pred,args.results,args.arm)
