"""Run pinned upstream GrowPatch G on one full-width extension, without scoring."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from generate_cases import check_source, digest

CASE = '0139_w056__07_extend_side_k40_s320__L0'
SECOND = '0139_w057__07_extend_side_k40_s320__L1'
TRIALS = dict(A=CASE, B=SECOND, C='0139_w057__07_extend_side_k40_s320__L0',
              D='0139_w058__07_extend_side_k40_s320__L0',
              E='0139_w058__07_extend_side_k40_s320__L1')


def options(parser):
    g=parser.add_mutually_exclusive_group()
    g.add_argument('--second',action='store_true')
    g.add_argument('--trial',choices=tuple(TRIALS))


def trial(args):
    return TRIALS['B' if args.second else args.trial or 'A']


RUNNER = '0c857fc1da404cda0bf2cda5d9d93611850d2849e3ef566a41ee3b667253596a'


def run(up,case,app,m7,normal,out):
    pins=check_source(up)
    if hashlib.sha256((up/'surfnet/infer/grow.py').read_bytes()).hexdigest()!=RUNNER:
        raise ValueError('wrong GrowPatch wrapper')
    sys.path[:0]=[str(up),str(up/'benchmark')]
    import bench
    from surfnet.infer.grow import grow_sheet
    from surfnet.common import tifxyz
    if case.name not in TRIALS.values() or not app.is_file() or not (normal/'metadata.json').exists():
        raise ValueError('check case and inputs')
    with np.load(case/'arrays.npz',allow_pickle=False) as src:
        if digest(src)!=pins['cases'][case.name]:
            raise ValueError('input differs from the original case')
        k,s=src['K'],src['S']
        seed=src['P'][k]
    out.mkdir()
    u=out/'run'
    bench.user_inputs(case,{'pitch_um':9.362},u)
    initial,v,_=tifxyz.read(u/'sheet')
    if not np.array_equal(v,k) or not np.array_equal(initial[k],seed):
        raise ValueError('seed differs')
    rep=grow_sheet(str(u/'sheet'),str(u/'known.png'),str(u/'area.png'),m7,
                   str(normal),9.362,str(app),str(u),threads=1)
    log=(u/'growpatch.log').read_text().lower()
    if (rep['growpatch_failed'] or rep['covered']<=0 or
            any(x in log for x in ('normal-grid fetch failed','ignoring unreadable','failed to fetch',
                                   'failed to read chunk','failed to load grid'))):
        raise ValueError('unusable GrowPatch output, inspect logs')
    q,vq,_=tifxyz.read(u/'surface')
    if (not np.array_equal(k|s,vq) or not np.isfinite(q[vq]).all() or
            not np.array_equal(q[k],seed) or not (q[s]>0).all()):
        raise ValueError('unexpected surface or moved seed')
    q=q.astype('<f4')
    np.savez_compressed(out/(case.name+'.npz'),Q=q,VQ=vq)
    print('registered XYZ',hashlib.sha256(q[vq].tobytes()).hexdigest(),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('up','cases','app','normal','out'):
        cli.add_argument(key,type=Path)
    cli.add_argument('m7')
    options(cli)
    a=cli.parse_args()
    run(a.up.resolve(),a.cases.resolve()/trial(a),a.app.absolute(),a.m7,
        a.normal.resolve(),a.out.resolve())
