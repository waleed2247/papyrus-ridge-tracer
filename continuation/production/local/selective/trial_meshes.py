"""Build local blinded-review inputs, then translate independent CT masks to area."""
from pathlib import Path
import os
import argparse
import csv
import json
import numpy as np
from scipy.ndimage import binary_propagation
import tifffile
import review_clock as clock
from evaluate import load,reference,require,blocks
from predict_review import SCANS,SCALE,digest


def weights(p):
    a,b,c,d=p[:-1,:-1],p[1:,:-1],p[1:,1:],p[:-1,1:]
    def norm(x):
        return np.linalg.norm(x,axis=-1)
    return (norm(np.cross(c-a,b-a))+norm(np.cross(d-a,c-a)))*(.009362**2/2)


def confirmed(good,area):
    require(good.shape==(area.shape[0]+1,area.shape[1]+1) and
            np.isin(good,[0,1]).all() and np.isfinite(area).all() and (area>=0).all(),'bad CT mask')
    ok=good[:-1,:-1]&good[1:,:-1]&good[1:,1:]&good[:-1,1:]
    start=np.zeros_like(ok,bool)
    start[:,0]=ok[:,0]
    return round(float(area[binary_propagation(start,mask=ok.astype(bool))].sum()),6)


def create(pred,work,scripts,trial):
    trial.mkdir()
    limits=[]
    for t in clock.SURFACES:
        folder=trial/t
        folder.mkdir()
        raw,arms,_,k,_=load(pred,t,True,scripts)
        p,n,half,limits3d=reference(t,work,raw,True)
        area=weights(p)
        limits.append(dict(surface=t,total_mm2=round(float(area.sum()),6)))
        np.savez(folder/'scoring.npz',target=p,quad_mm2=area,seed=arms['growpatch'][:,:39*k+1])
        with (pred/('sstrip'+t)/'scores.csv').open() as f:
            rows={r['method']:r for r in csv.DictReader(f)}
        low=np.floor(np.minimum.reduce([q.min((0,1)) for q in arms.values()]))
        high=np.ceil(np.maximum.reduce([q.max((0,1)) for q in arms.values()]))
        meta=dict(format='tifxyz',type='seg',volume=SCANS['139'][0],level=0,
                  scale=[k*SCALE]*2,bbox=[low.tolist(),high.tolist()])
        for arm in clock.ARMS:
            q=arms[arm]
            blocks(q,arms['growpatch'],k)
            require(digest(q)==rows[arm]['xyz_sha256'] and
                    float(rows[arm]['total_mm2'])==limits[-1]['total_mm2'],'score mismatch')
            out=folder/arm
            out.mkdir()
            for i,axis in enumerate('xyz'):
                tifffile.imwrite(out/(axis+'.tif'),q[...,i],metadata=None)
            (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    clock.write(trial/'areas.csv','surface total_mm2',limits)


def decide(trial,blind):
    with (blind/'areas.csv').open(newline='') as f:
        table=list(csv.DictReader(f))
    require(len(table)==9,'incomplete pilot')
    clock.validate_codes(table)
    require(all(r['surface'] in clock.SURFACES for r in table),'incorrect surface')
    newly_scored=[]
    for row in table:
        t,code=row['surface'],row['code']
        require(t in clock.SURFACES and clock.mesh(blind/code)==row['final_sha256'],'wrong task')
        mask=blind/(code+'.tif')
        if row['independent_ct']=='unresolved':
            require(not mask.exists() and float(row['connected_mm2'])==0,'unresolved task')
            continue
        require(row['independent_ct']=='verified','CT decision required')
        with np.load(trial/t/'scoring.npz') as data:
            q=np.stack([tifffile.imread(blind/code/(a+'.tif')) for a in 'xyz'],-1)
            seed=data['seed']
            k=(seed.shape[1]-1)//39
            meta=json.loads((blind/code/'meta.json').read_bytes())
            require(q.shape==(15*k+1,359*k+1,3) and np.isfinite(q).all() and (q>0).all()
                    and np.array_equal(q[:,:seed.shape[1]],seed)
                    and np.allclose(meta['scale'],[k*SCALE]*2)
                    and str(meta['volume'])==SCANS['139'][0] and meta['level']==0,
                    'changed seed or frame')
            good=tifffile.imread(mask)
            require(good.dtype.kind in 'bui','expected 0/1 integer mask')
            value=confirmed(good,data['quad_mm2'])
            if row['connected_mm2']:
                require(float(row['connected_mm2'])==value,(code,'CT mask area must equal',value))
            else:
                row['connected_mm2']=str(value)
                newly_scored.append(code)
    if newly_scored:
        clock.write(blind/'scored.csv',clock.JUDGMENT,table)
        os.replace(blind/'scored.csv',blind/'areas.csv')
    print('CT mask accounting and frame checks passed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(required=True)
    for fn,params in [(create,'pred work scripts trial'),(decide,'trial blind')]:
        cli=commands.add_parser(fn.__name__)
        for param in params.split():
            cli.add_argument(param,type=Path)
        cli.set_defaults(fn=fn)
    args=vars(parser.parse_args())
    args.pop('fn')(**args)
