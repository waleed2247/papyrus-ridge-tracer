"""Apply the unchanged smooth and local edits to one additional trial."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import numpy as np

from new_grow import inventory, NAMES, arrays_sha
from predict import REGION, read
from repair import proposal
from coherent import coherent
from fetch_support import fetch, keys
from snap import samples


def one(work,level,trial,download=False):
    rec=inventory(work)[trial]
    name=rec['case']+'.npz'
    q,v=read(work/('gp'+trial)/name,True)
    mask=q[REGION]
    if arrays_sha(mask[:,:40])!=rec['seed_sha256']:
        raise ValueError('seed mismatch')
    report=json.loads((work/('gp'+trial)/'run/report.json').read_bytes())
    if report['growpatch_failed'] or not 0<float(report['covered'])<=1:
        raise ValueError('failed baseline')
    with np.load(work/'forecasts'/(trial+'.npz'),allow_pickle=False) as f:
        w,t=f['wide'],f['transport']
    needed=['.zarray']+keys(mask)
    file=Path(__file__).with_name('support-'+trial+'.json')
    original=json.loads(file.read_bytes()) if file.is_file() else None
    if original and set(original)!=set(needed):
        raise ValueError('different M7 footprint')
    def tile(k):
        if not download and not (level/k).exists():
            raise FileNotFoundError(level/k)
        return fetch(level,k,original)
    with ThreadPoolExecutor(5) as pool:
        pins=dict(pool.map(tile,needed))
    used={}
    sm,bias=coherent(mask,40,lambda xyz:samples(level,xyz,used))
    if not used.items()<=pins.items():
        raise ValueError('changed M7 tiles')
    changed,info=proposal(sm,w,t)
    data=dict(trial=trial,case=rec['case'],coverage=report['covered'],bias=round(bias,9),**info)
    for arm,grid in [('growpatch',mask),('smooth',sm),('local',changed)]:
        out=work/arm
        out.mkdir(exist_ok=True)
        result=q.copy()
        result[REGION]=grid
        data[arm+'_sha256']=arrays_sha(grid)
        with (out/name).open('xb') as stream:
            np.savez_compressed(stream,Q=result,VQ=v)
    with (work/file.name).open('x') as f:
        f.write(json.dumps(pins,indent=2,sort_keys=True)+'\n')
    with (work/('prediction-'+trial+'.json')).open('x') as f:
        f.write(json.dumps(data,indent=2)+'\n')
    return data


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('level',type=Path)
    p.add_argument('trial',choices=NAMES)
    p.add_argument('--download',action='store_true',help='populate missing public M7 level 0 chunks')
    a=p.parse_args()
    print(one(a.work,a.level,a.trial,a.download))
