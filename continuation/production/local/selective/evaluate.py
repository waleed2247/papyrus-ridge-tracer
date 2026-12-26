"""Score only completed, hash-checked proposals on fixed original reference sites."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np
from predict_review import HERE,digest,stock,read
from compare_blend import upstream
from crop_check import global_errors,areas
from generate_cases import digest as case_hash


def require(test,label):
    if not test:
        raise ValueError(label)


def reference(t,work,mesh,strip):
    records=stock(t)
    case=records['growpatch']['case']
    path=work/'cases'/case
    folder=HERE.parent
    half=json.loads((path/'case.json').read_bytes())['spacing_vox']/2
    locked=json.loads((HERE/'reference.json').read_bytes())[t]
    require(locked['case']==case and half==locked['spacing_vox']/2,'reference spacing')
    if t in 'ABCDE':
        pin=json.loads((folder.parents[1]/'benchmark_pins.json').read_bytes())['cases'][case]
    else:
        with (folder/'inventory.csv').open() as f:
            row,=[x for x in csv.DictReader(f) if x['trial']==t]
            pin=row['sha256']
            require(half==float(row['spacing_vox'])/2,'spacing')
    with np.load(path/'arrays.npz',allow_pickle=False) as a:
        require(case_hash(a)==pin,'reference hash')
        k,s=a['K'],a['S']
        band=slice(152,168) if strip else slice(None)
        require(a['V'][s|k].all() and (k&s).sum()==0 and
                np.array_equal(mesh[:,:40],a['P'][k].reshape(320,40,3)[band]),'seed')
        p=a['P'][s].reshape(320,320,3)[band].astype(float)
        n=a['N'][s].reshape(320,320,3)[band].astype(float)
        require(half>2 and np.isfinite(p).all() and np.allclose(np.linalg.norm(n,axis=2),1),'reference')
        require(digest(a['N'])==locked['normals'],'reference normals')
        if t not in 'ABCDE':
            require(digest(a['N'])==row['normals_sha256'],'normals hash')
        crop=np.concatenate((mesh[:,:40],p),axis=1)
        limits=crop.min((0,1))-100,crop.max((0,1))+100
    return p,n,half,limits


def score(q,p,n,half,limits):
    valid=((q>=limits[0]) & (q<=limits[1])).all(2)
    require(np.isfinite(q).all() and (q>0).all(),'invalid prediction')
    depth,seen=global_errors(q.astype(float),valid,p,n)
    require(np.isfinite(depth).all() and seen.shape==p.shape[:2],'missing geometry')
    bad=~seen | (abs(depth)>=half)
    return bad,dict(sites=bad.size,bad=int(bad.sum()),uncovered=int((~seen).sum()),
                    failed=int(bad.mean()>.10),**areas(p,~bad))


def blocks(q,raw,k):
    require(q.shape==raw.shape and q.shape[1]==359*k+1 and
            np.array_equal(q[:,:39*k+1],raw[:,:39*k+1]),'different checked edge')
    moved=(q!=raw).any(2)
    i,j=np.where(moved)
    # Each interpolated vertex belongs to the next original row and column.
    changed=set(zip(((i+k-1)//k)//40,(((j+k-1)//k)-40)//40))
    return len(changed),int(moved.sum())


def load(pred,t,strip,scripts):
    where=pred/(('strip' if strip else 'full')+t)
    audit=json.loads((where/'audit.json').read_bytes())
    raw=np.load(where/'raw.npy')
    smooth=np.load(where/'smooth.npy')
    candidate=read(where/'candidate')
    require([digest(x) for x in (raw,smooth,candidate)]==
            [audit[x+'_sha256'] for x in ('input','smooth','output')],'prediction digests')
    expected=stock(t)
    if not strip:
        require(digest(raw)==expected['growpatch']['xyz_sha256'] and
                digest(smooth)==expected['smooth']['xyz_sha256'],'historical controls')
    else:
        require(digest(raw)==digest(np.load(pred/('full'+t)/'raw.npy')[152:168]),'strip')
    arms=dict(growpatch=raw,smooth=smooth,selective=candidate)
    times=dict(growpatch=0,smooth=audit['smooth_s'],selective=audit['solve_s'])
    factor=1
    if strip:
        tb=upstream(scripts)
        path=pred/('blend'+t)
        report=json.loads((path/'report.json').read_bytes())
        blend=np.load(path/'blend.npy')
        foreground=json.loads((path/'support.json').read_bytes())
        common=foreground.keys() & audit['m7'].keys()
        require(len(common)>1 and all(foreground[x]==audit['m7'][x] for x in common),'M7 mismatch')
        pins=HERE/'results'/'strip_support.json'
        if pins.exists():
            require((foreground|audit['m7']).items()<=json.loads(pins.read_bytes()).items(),'strip pins')
        require(digest(raw)==report['input_sha256'] and digest(blend)==report['output_sha256']
                and report['mode']=='shared' and report['spacing_vox']==32,'blend provenance')
        factor=report['upsample']
        require(1<=factor<=8,'invalid upsampling')
        for method,q in arms.items():
            up,ok=tb.upsample(q,np.ones(q.shape[:2],bool),factor)
            require(ok.all() and np.array_equal(up[::factor,::factor],q),'resampling')
            arms[method]=up.astype('<f4')
        arms.update(blend=blend,original=raw)
        times.update(blend=report['solve_s'],original=0)
    return raw,arms,times,factor,audit


def evaluate(t,work,pred,out,scripts,strip):
    raw,arms,times,factor,audit=load(pred,t,strip,scripts)
    p,n,half,limits=reference(t,work,raw,strip)
    cohort='additional' if t in 'FGH' else 'original'
    with (HERE.parent/cohort/'global.csv').open() as f:
        controls={r['method']:r for r in csv.DictReader(f) if r['trial']==t}
    rows=[]
    maps={}
    for method,q in arms.items():
        stock_grid=raw if method=='original' else arms['growpatch']
        k=1 if method=='original' else factor
        touched,moved=blocks(q,stock_grid,k)
        bad,r=score(q,p,n,half,limits)
        if not strip and method in ('growpatch','smooth'):
            for key in ('bad','uncovered','connected_mm2','failed'):
                require(r[key]==float(controls[method][key]),(method,t,key,r[key],controls[method][key]))
        maps[method]=bad
        base=maps['growpatch']
        record=dict(surface=t,method=method,upsample=k,**r,
                    fixed=int((base&~bad).sum()),damaged=int((~base&bad).sum()),
                    changed=moved,blocks=touched,seconds=times[method],xyz_sha256=digest(q))
        print(t,method,r['bad'],r['connected_mm2'],touched,flush=True)
        rows.append(record)
    out.mkdir()
    np.savez_compressed(out/'maps.npz',**maps)
    with (out/'scores.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('t',choices=list('ABCDEFGH'))
    for name in ('work','pred','out'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--scripts',type=Path)
    parser.add_argument('--strip',action='store_true')
    evaluate(**vars(parser.parse_args()))
