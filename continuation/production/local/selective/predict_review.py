"""Generate selective candidates on registered runs, without opening a reference."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np
import tifffile
from selective import HERE, propose
from refine import read, masks, SCALE, SCANS
from snap import samples
from coherent import coherent


def digest(q):
    return sha256(q.astype('<f4',copy=False).tobytes()).hexdigest()


def stock(t):
    path=HERE.parent/('original' if t in 'ABCDE' else 'additional')/'scores.csv'
    with path.open() as f:
        return {r['method']:r for r in csv.DictReader(f) if r['trial']==t}


def write(folder,q):
    folder.mkdir()
    for i,axis in enumerate('xyz'):
        tifffile.imwrite(folder/(axis+'.tif'),q[...,i].astype('<f4'),metadata=None)
    meta=dict(type='seg',format='tifxyz',scale=[SCALE,SCALE],volume=SCANS['139'][0],level=0,
              bbox=[q.min((0,1)).tolist(),q.max((0,1)).tolist()])
    (folder/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    if not np.array_equal(q,read(folder)):
        raise ValueError('TIFXYZ round trip')


def queue(folder,q,candidate,report):
    """List the largest shift in each review block, using crop-local indices."""
    order=[]
    h=min(len(q),40)
    for i,j in zip(*np.nonzero(report['selected'])):
        r,c=h*i,40+40*j
        block=np.s_[r:r+h,c:c+40]
        shift=np.linalg.norm(candidate[block].astype(float)-q[block],axis=2)
        if not shift.any():
            continue
        y,x=np.unravel_index(shift.argmax(),shift.shape)
        a,b=r+y,c+x
        order.append(dict(row=r,column=c,height=h,width=40,peak_row=a,peak_column=b,
                          **dict(zip('xyz',map(float,q[a,b]))),shift_vox=float(shift.max()),
                          energy=report['energy'][i][j]))
    order.sort(key=lambda item:-item['energy'])
    with (folder/'review.csv').open('x',newline='') as f:
        cols='row column height width peak_row peak_column x y z shift_vox energy'.split()
        writer=csv.DictWriter(f,cols,lineterminator='\n')
        writer.writeheader()
        writer.writerows(order)


def predict(run,level,out,strip=False,trial=None):
    if out.exists() or out.is_symlink() or any(out.resolve().is_relative_to(d.resolve())
                                              for d in (run,level)):
        raise ValueError('use a fresh output outside the inputs')
    _,foot,k,full=masks(run/'known.png',run/'area.png',read(run/'surface'))
    if k!=40 or full.shape!=(320,360,3):
        raise ValueError('expected registered 320 by 360')
    pins=None
    if trial:
        records=stock(trial)
        if digest(full)!=records['growpatch']['xyz_sha256']:
            raise ValueError('different stock')
        source=(HERE.parents[1]/('m7-'+trial.lower()+'.json') if trial in 'ABCDE'
                else HERE.parent/('support-'+trial+'.json'))
        pins=json.loads(source.read_bytes())
    used={'.zarray':sha256((level/'.zarray').read_bytes()).hexdigest()}
    q=full[152:168].copy() if strip else full
    if used['.zarray']!='bfa5674dd57fdfc8f1c1a19b48374797227ac7d27c899a0d4bdb7105c8cbe730':
        raise ValueError('expected PHerc. 139 M7 L0')
    def sample(points):
        return samples(level,points,used)
    start=time.perf_counter()
    candidate,report=propose(q,k,sample)
    elapsed=time.perf_counter()-start
    report.update(input_sha256=digest(q),output_sha256=digest(candidate),
                  solve_s=round(elapsed,4),changed=int((q!=candidate).any(2).sum()))
    if trial:
        start=time.perf_counter()
        try:
            control,_=coherent(q,k,sample)
        except ValueError as exc:
            if str(exc)!='too few votes for bias calibration' or report['bias'] is not None:
                raise
            control=q.copy()
        report.update(smooth_s=round(time.perf_counter()-start,4),smooth_sha256=digest(control))
        if not strip and digest(control)!=records['smooth']['xyz_sha256']:
            raise ValueError('different smoothing')
        if not strip and not used.items()<=pins.items():
            raise ValueError('M7 bytes differ')
        if strip and any(pins[x]!=v for x,v in used.items() if x in pins):
            raise ValueError('different shared M7 chunks')
    out.mkdir()
    write(out/'candidate',candidate)
    queue(out,q,candidate,report)
    if trial:
        np.save(out/'raw.npy',q)
        np.save(out/'smooth.npy',control)
    report.update(m7=used)
    (out/'audit.json').write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n')
    return report


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for field in ('run','level','out'):
        p.add_argument(field,type=Path)
    p.add_argument('--trial',choices=list('ABCDEFGH'),help='replay the frozen comparison only')
    p.add_argument('--strip',action='store_true',help='process only central 16 rows')
    a=p.parse_args()
    r=predict(**vars(a))
    print(r['changed'],'changed nodes,',np.sum(r['selected']),'proposed review blocks')
