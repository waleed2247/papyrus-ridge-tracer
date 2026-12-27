"""Score real paired tiles only after saving the prediction receipt."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

SETS={'paris':7.91,'interior':2.399}
METHODS=['villa','harmonic','bend','ridge']


def receipt(folder):
    files=['index.csv','train.npy','paris.npy','interior.npy','map-0.npy','map-1.npy']
    files.extend(f'{k}-{m}-{j}.npy' for k in SETS for m in METHODS for j in (0,1))
    return {name:sha256((folder/name).read_bytes()).hexdigest() for name in files}


def normals(t):
    a=t[:,1:-2,1:-2]
    b=t[:,1:-2,2:-1]
    c=t[:,2:-1,2:-1]
    d=t[:,2:-1,1:-2]
    return np.stack([np.cross(b-a,c-a),np.cross(c-a,d-a)],-2)


def calc(y,p,pitch):
    # Compare the 49 corresponding vertices. Also check both triangles of each
    # affected cell, including those joining the window back to its fixed rim.
    base=y.astype(float)
    out=base.copy()
    if p.shape!=(len(y),7,7,3) or not np.isfinite(p).all():
        raise ValueError('invalid result')
    out[:,2:-2,2:-2]=p
    delta=(out-base)[:,2:-2,2:-2]*pitch
    diff=np.linalg.norm(delta,axis=-1)
    across=base[:,2:-2,3:-1]-base[:,2:-2,1:-3]
    down=base[:,3:-1,2:-2]-base[:,1:-3,2:-2]
    n=np.cross(across,down)
    norm=np.linalg.norm(n,axis=-1)
    if (norm<=1e-8).any():
        raise ValueError('reference normal undefined')
    h=abs(np.sum(delta*n,axis=-1)/norm)
    flip=(normals(base)*normals(out)).sum(-1)<=0
    return diff.max((1,2)),h.max((1,2)),flip.sum((1,2,3)),np.mean(diff,axis=(1,2))


def stats(a,h,flips,avg):
    return dict(n=len(a),pass38=int((a<=38).sum()),median=float(np.median(a)),
                p95=float(np.percentile(a,95)),over100=int((a>100).sum()),
                median_normal_max=float(np.median(h)),mean_error=float(avg.mean()),
                flipped_tiles=int((flips>0).sum()),nonpositive_triangles=int(flips.sum()))


def paired(a,b):
    return dict(recovered=int(((a<=38)&(b>38)).sum()),lost=int(((a>38)&(b<=38)).sum()),
                smaller_max=int((a<b).sum()),larger_max=int((a>b).sum()),
                median_change=float(np.median(a-b)))


def run(d):
    if receipt(d)!=json.loads((d/'lock.json').read_text()):
        raise ValueError('predictions changed')
    table=list(csv.DictReader((d/'index.csv').open()))
    summary={}
    with (d/'cases.csv').open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['set','segment','row','col','id','guide','method','max_um','normal_max_um','flips','mean_um'])
        for k,pitch in SETS.items():
            vals=np.load(d/(k+'.npy'),allow_pickle=False)
            sites=[r for r in table if r['set']==k]
            if len(sites)!=len(vals):raise ValueError('wrong index')
            summary[k]={}
            for j in (0,1):
                record={}
                errors={}
                for m in METHODS:
                    a=np.load(d/f'{k}-{m}-{j}.npy',allow_pickle=False)
                    if j and not np.array_equal(a[:,3,3],vals[:,5,5]):
                        raise ValueError('guide changed')
                    result=calc(vals,a,pitch)
                    record[m]=stats(*result)
                    errors[m]=result[0]
                    for i,(r,ma,h,fl,avg) in enumerate(zip(sites,*result)):
                        w.writerow([k,r['segment'],r['row'],r['column'],i,j,m,ma,h,fl,avg])
                record['vs_villa']=paired(errors['ridge'],errors['villa'])
                record['vs_bend']=paired(errors['ridge'],errors['bend'])
                if not j:
                    gain=errors['villa']-errors['ridge']
                    ids=[np.argmax(gain),np.argmin(gain),np.argmin(abs(gain-np.median(gain)))]
                    record['examples']={name:dict(id=int(i),**sites[i]) for name,i in zip(('gain','loss','typical'),ids)}
                summary[k][str(j)]=record
    summary['primary']=all(s['0']['ridge']['pass38']>s['0']['villa']['pass38'] and
                         s['0']['ridge']['median']<s['0']['villa']['median'] for s in summary.values())
    (d/'results.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print('primary',summary['primary'])


if __name__=='__main__':
    folder=Path(sys.argv[2])
    if sys.argv[1]=='lock':
        with (folder/'lock.json').open('x') as fp:
            print(json.dumps(receipt(folder),indent=2),file=fp)
    elif sys.argv[1]=='score':
        run(folder)
    else:
        raise SystemExit('evaluate.py lock|score DIRECTORY')
