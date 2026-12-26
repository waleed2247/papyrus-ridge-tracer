"""Run the original unmodified GrowPatch wrapper on one of three new cases."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from new_cases import HERE, NAMES, check_source, digest, arrays_sha
sys.path.insert(0,str(HERE.parent))
from growpatch import RUNNER


def inventory(work):
    if (work/'inventory.csv').read_bytes()!=(HERE/'inventory.csv').read_bytes():
        raise ValueError('different new cases')
    with (HERE/'inventory.csv').open() as f:
        records={r['trial']:r for r in csv.DictReader(f)}
    if {k:v['case'] for k,v in records.items()}!=NAMES:
        raise ValueError('inventory mismatch')
    return records


def run(up,work,app,m7,normal,trial):
    check_source(up)
    if sha256((up/'surfnet/infer/grow.py').read_bytes()).hexdigest()!=RUNNER:
        raise ValueError('wrong GrowPatch wrapper')
    sys.path[:0]=[str(up),str(up/'benchmark')]
    import bench
    from surfnet.infer.grow import grow_sheet
    from surfnet.common import tifxyz
    import torch
    torch.set_num_threads(1)
    rec=inventory(work)[trial]
    case=work/'cases'/rec['case']
    with np.load(case/'arrays.npz',allow_pickle=False) as a:
        k,s=a['K'],a['S']
        seed=a['P'][k]
        if digest(a)!=rec['sha256'] or arrays_sha(seed)!=rec['seed_sha256']:
            raise ValueError('input mismatch')
    out=work/('gp'+trial)
    out.mkdir()
    u=out/'run'
    bench.user_inputs(case,{'pitch_um':9.362},u)
    q,v,_=tifxyz.read(u/'sheet')
    if not np.array_equal(v,k) or not np.array_equal(q[k],seed):
        raise ValueError('seed mismatch')
    rep=grow_sheet(str(u/'sheet'),str(u/'known.png'),str(u/'area.png'),m7,
        str(normal),9.362,str(app),str(u),threads=1,log=lambda _:None)
    log=(u/'growpatch.log').read_text().lower()
    if (rep['growpatch_failed'] or not 0<rep['covered']<=1 or
            'loaded normal grid level 0' not in log or
            any(x in log for x in ('normal-grid fetch failed','ignoring unreadable',
                'failed to fetch','failed to read chunk','failed to load grid','[error]'))):
        raise ValueError('unusable GrowPatch output, inspect logs')
    q,v,_=tifxyz.read(u/'surface')
    if not np.array_equal(v,k|s) or not np.array_equal(q[k],seed) or not (q[v]>0).all():
        raise ValueError('incomplete fit or moved seed')
    q=q.astype('<f4')
    np.savez_compressed(out/(case.name+'.npz'),Q=q,VQ=v)
    print(trial,'coverage',rep['covered'],'registered XYZ',arrays_sha(q[v]),flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for key in ('up','work','app','normal'):
        parser.add_argument(key,type=Path)
    parser.add_argument('m7')
    parser.add_argument('trial',choices=NAMES)
    a=parser.parse_args()
    run(a.up.resolve(),a.work.resolve(),a.app.absolute(),a.m7,a.normal.resolve(),a.trial)
