"""Independent registration and closest-triangle check of 53 or 88 native trials.

Common reference meshes, tolerance and region with score_native.py. Recompute
the registered shapes, normals and area with NumPy and SciPy, without using
the published masks to choose sampling points. The upstream bridge is needed
only in cases with missing coverage. A failed run is charged, never omitted.
"""
from argparse import ArgumentParser
import csv
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import binary_propagation, gaussian_filter

from score_native import TRANSFER, native, records, require
from prepare332 import FRAME, PITCH, SPACING, digest, layout, references, upstream, check_inputs
from score332 import read_surface, load_pair
sys.path.insert(0,str(TRANSFER.parent))
from crop_check import global_errors, full_quads


def project(run, q, valid, offset):
    """Derive both sampling increments and phase from the checked sheet only."""
    sheet, known, _, _, _ = native(run/'sheet')
    k, s = layout()
    require(np.array_equal(known,k) and (sheet[~k]==-1).all(),'known-only input')
    seed = sheet[k].reshape(40,40,3)
    step = np.asarray([20./np.median(np.linalg.norm(np.diff(seed,axis=i),axis=-1))
                       for i in (0,1)])
    require(np.isfinite(step).all() and min(step)>0,'seed spacing')
    phase = np.array(np.nonzero(k)).min(1) % step
    rc = (np.array(np.nonzero(s))-phase[:,None])/step[:,None]+np.array(offset)[:,None]
    limit = np.array(valid.shape)[:,None]-1
    direct = ((rc>=0)&(rc<=limit)).all(0)
    i,j = np.clip(np.floor(rc).astype(int),0,limit-1)
    direct &= full_quads(valid)[i,j]
    r,c = (rc-np.stack([i,j]))[...,None]
    growth = ((1-r)*(1-c)*q[i,j]+r*(1-c)*q[i+1,j]+
               (1-r)*c*q[i,j+1]+r*c*q[i+1,j+1])
    missing = s.copy()
    missing[s] = ~direct
    sheet[s & ~missing] = growth[direct]
    if missing.any():
        from surfnet.infer.surface import thin_plate_fill
        sheet = thin_plate_fill(sheet,(k|s)&~missing,missing)
    return sheet[FRAME].astype('<f4').astype(float),int(missing.sum())


def reference_metrics(grid):
    g=grid.astype(float)
    w=gaussian_filter(np.ones(g.shape[:2]),2,mode='constant')
    z=gaussian_filter(g,(2,2,0),mode='constant')/w[...,None]
    n=np.cross(*np.gradient(z,axis=(0,1)))
    norm=np.linalg.norm(n,axis=2)
    require(norm.min()>1e-9,'reference normals')
    a,b,c,d=g[:-1,40:-1],g[1:,40:-1],g[1:,41:],g[:-1,41:]
    weights=sum(np.linalg.norm(np.cross(c-a,t-a),axis=2) for t in (b,d))*(PITCH/1000.)**2/2
    require((weights>0).all(),'reference area')
    return g,(n/norm[...,None])[:,40:],weights


def score(ref,q):
    g,n,weights=ref
    if q is None:
        return np.full((40,40),2,dtype='u1'),0.
    within=((q>=g.min((0,1))-100)&(q<=g.max((0,1))+100)).all(-1)
    depth,seen=global_errors(q,within,g[:,40:],n)
    half=SPACING/2
    credit=np.where(seen,((half-abs(depth))/(half-2)).clip(0,1),0.)
    return np.where(seen,(abs(depth)>=half).astype('u1'),2),round(100*round(float(credit.mean()),4),2)


def area(weights,label):
    valid=full_quads(label==0)
    start=np.zeros_like(valid)
    start[:,0]=valid[:,0]
    return round(float(weights[binary_propagation(start,mask=valid)].sum()),9)


def inputs(work,pairs,pred,confirm):
    if confirm:
        from confirm import inventory, reference, raw_status
        entries=inventory(work)
        grids=((r,reference(work,r)) for r in entries)
    else:
        entries=records(TRANSFER/'cases.csv')
        grids=references(work)
    plans=records(pairs/'cases.csv')
    for plan,row,(info,grid) in zip(plans,entries,grids,strict=True):
        require(row==info=={k:plan[k] for k in row},'case inventory')
        name=row['case']
        run=pairs/name/'run'
        if confirm:
            check_inputs(run,grid)
            report,failed=raw_status(run)
            if failed:
                yield row,grid,dict(growpatch=None,native_smooth=None),dict(bridged=1600,failed=1)
                continue
            raw=read_surface(run/'surface',grid)
            coverage=report['covered']
        else:
            status,coverage,raw,registered,_=load_pair(pairs/name,grid)
            require(status=='ok' and coverage>0,name+' baseline')
        base,v,offset,scale,_=native(run/'growpatch')
        _,seed,_,_,_=native(run/'seed')
        i,j=np.nonzero(seed)
        i+=offset[0]
        j+=offset[1]
        inside=(i>=0)&(i<v.shape[0])&(j>=0)&(j<v.shape[1])
        i,j=i[inside],j[inside]
        expected,bridged=project(run,base,v,offset)
        require(np.array_equal(raw,expected) and round((1600-bridged)/1600,4)==coverage,name+' registration')
        out={'growpatch':expected}
        if not confirm:
            out['registered_smooth']=registered
        for arm,folder in [('native_smooth','candidate' if confirm else 'smooth')]+(
                [] if confirm else [('native_ct','candidate')]):
            q,keep,shift,z,_=native(pred/name/folder)
            require(np.array_equal(v,keep) and offset==shift and np.array_equal(scale,z)
                    and np.array_equal(q[i,j],base[i,j]),name+' changed footprint, offset, scale or seed')
            fitted,missing=project(run,q,v,offset)
            require(bridged==missing and np.array_equal(fitted[:,:40],raw[:,:40]),name+' coverage or seed')
            out[arm]=fitted
        yield row,grid,out,dict(bridged=bridged,failed=0)


def compare(work,up,pairs,pred,scores,smooth):
    upstream(up)
    import torch
    torch.set_num_threads(1)
    confirm=pred is None
    if confirm:
        pred=pairs/'edits'
        scores=pairs/'results'
    def table(path):
        data=records(path/'counts.csv')
        index={(r['case'],r['method']):r for r in data}
        require(len(index)==len(data)==(176 if confirm else 159),'count table size')
        return index
    counts=table(scores)
    others=counts if confirm else table(smooth)
    with np.load(scores/'masks.npz',allow_pickle=False) as a, np.load(
            (scores if confirm else smooth)/'masks.npz',allow_pickle=False) as b:
        for info,grid,arms,state in inputs(work,pairs,pred,confirm):
            name=info['case']
            ref=reference_metrics(grid)
            masks,alternative=a[name],b[name]
            require(masks.shape==alternative.shape==((2 if confirm else 3),40,40)
                    and np.array_equal(masks[:2],alternative[:2]),name+' control maps')
            for method,q in arms.items():
                if method=='native_smooth' and not confirm:
                    original,mask=others[name,'local'],alternative[2]
                else:
                    key,pos={'growpatch':('growpatch',0),'registered_smooth':('smooth',1),
                             'native_ct':('local',2),'native_smooth':('native_smooth',1)}[method]
                    original,mask=counts[name,key],masks[pos]
                require(original['xyz_sha256']==('' if q is None else digest(q)),name+' '+method+' XYZ')
                old_bad=int(original['bad'])
                old_area=float(original['connected_mm2'])
                require(set(np.unique(mask))<={0,1,2} and np.count_nonzero(mask)==old_bad
                        and int((mask==2).sum())==int(original['uncovered'])
                        and int((mask==1).sum())==int(original['distant'])
                        and int(old_bad>160)==int(original['failed'])
                        and area(ref[-1],mask)==old_area,name+' upstream mask')
                label,value=score(ref,q)
                bad=int(np.count_nonzero(label))
                mm=area(ref[-1],label)
                yield dict(case=name,cohort=info['cohort'],method=method,
                    gp_failed=state['failed'],bridged=state['bridged'],
                    pass_fail_changes=int(((label==0)!=(mask==0)).sum()),
                    coverage_changes=int(((label==2)!=(mask==2)).sum()),
                    bad_change=bad-old_bad,score_change=round(value-float(original['score']),2),
                    area_change_mm2=round(mm-old_area,9),global_bad=bad,global_score=value,
                    global_connected_mm2=mm,global_failed=int(bad>160))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('work','up','pairs'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--confirm',action='store_true',help='the third argument is the 88-case confirm.py output')
    for option in ('pred','scores','smooth'):
        cli.add_argument('--'+option,type=Path)
    a=cli.parse_args()
    optional=(a.pred,a.scores,a.smooth)
    if (a.confirm and any(optional)) or (not a.confirm and not all(optional)):
        cli.error('use either --confirm or all three of --pred, --scores and --smooth')
    rows=list(compare(a.work,a.up,a.pairs,*optional))
    require(len(rows)==(176 if a.confirm else 212),'output size')
    writer=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
