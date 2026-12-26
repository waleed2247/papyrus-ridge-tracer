"""Run the upstream GrowPatch wrapper on 53 precommitted, known-only inputs."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path

import numpy as np
from prepare332 import upstream, PITCH, layout, digest

HERE = Path(__file__).resolve().parent


def run(up, root, app, normal, m7, jobs=1, group='all'):
    upstream(up)
    import torch
    from surfnet.infer.grow import grow_sheet
    from surfnet.common import tifxyz
    torch.set_num_threads(1)
    expected = (HERE/'cases.csv').read_bytes()
    if (root/'cases.csv').read_bytes() != expected:
        raise ValueError('case inventory changed')
    if not app.is_file() or not (m7/'.zattrs').is_file():
        raise ValueError('missing AppRun or M7 data')
    meta = json.loads((normal/'metadata.json').read_bytes())
    if (meta['grid-step'], meta['input-level'], meta['spiral-step']) != (64,0,20):
        raise ValueError('unexpected normal-grid parameters')
    k,s = layout()
    with (root/'cases.csv').open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if group == 'all' or
                (r['cohort']=='graph') == (group=='graph')]
    if len(rows) != dict(all=53, atlas=10, graph=43)[group]:
        raise ValueError('incomplete group')

    def one(info):
        case = info['case']
        u = root/case/'run'
        if any((u/name).exists() for name in ('seed','report.json','surface','growpatch')):
            raise ValueError('use a fresh prepared directory for '+case)
        initial, known, _ = tifxyz.read(u/'sheet')
        if not np.array_equal(known,k) or digest(initial[k])!=info['seed_sha256']:
            raise ValueError('unexpected seed in '+case)
        rep = grow_sheet(str(u/'sheet'),str(u/'known.png'),str(u/'area.png'),str(m7),
                         str(normal),PITCH,str(app),str(u),threads=1,log=lambda _:None)
        log = (u/'growpatch.log').read_text().lower()
        if any(x in log for x in ('normal-grid fetch failed','ignoring unreadable',
                'failed to fetch','failed to read chunk','failed to load grid','[error]')):
            raise ValueError('data error in '+case+' (inspect log)')
        if not rep['growpatch_failed']:
            if 'loaded normal grid level 0' not in log or 'voxelsize: 9.596' not in log:
                raise ValueError('unconfirmed registration '+case)
            q, v, _ = tifxyz.read(u/'surface')
            if not np.array_equal(v,k|s) or not np.array_equal(q[k],initial[k]):
                raise ValueError('bad footprint or moved seed '+case)
        print(case,rep['covered'],rep['seconds'],rep['growpatch_failed'],flush=True)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(one,rows))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for name in ('up','root','app','normal','m7'):
        p.add_argument(name,type=Path)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--group',choices=('all','atlas','graph'),default='all')
    a=p.parse_args()
    run(a.up.resolve(),a.root.resolve(),a.app.absolute(),a.normal.resolve(),a.m7.absolute(),a.jobs,a.group)
