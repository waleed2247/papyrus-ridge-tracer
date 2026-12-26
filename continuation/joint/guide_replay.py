"""Run GUIDE_PLAN.md on the frozen surfaces and check against the full-grid scores."""
import argparse
from pathlib import Path
import sys

import numpy as np
from replay import ROOT, SPACING, digest, rows, save, json, GROUPS, references
from guide import distance

MODES = ('wide','joint','pilot')
CONDITIONS = ('center','minus','plus')


def run(work,out):
    import torch
    torch.set_num_threads(1)
    expected = json.loads((ROOT/'benchmark_pins.json').read_bytes())['files']
    for f in ('surfnet/common/geometry.py','surfnet/eval/score_gpu.py',
              'surfnet/infer/surface.py','benchmark/bench.py'):
        if digest((work/'solver'/f).read_bytes())!=expected[f]:
            raise ValueError('unexpected scorer')
    sys.path.insert(0,str(work/'solver'))
    from surfnet.eval.score_gpu import score_surface
    from surfnet.infer.surface import normals
    results = []
    pins = rows(out/'predictions.csv')
    base = rows(out/'results.csv')
    for group, *_ in GROUPS:
        for name,p,v,s in references(work/group):
            idx = len(results)
            if pins[idx]['patch']!=name or base[idx]['patch']!=name:
                raise ValueError('changed inventory')
            n = normals(torch.tensor(p,dtype=torch.float64),torch.tensor(v),None).numpy()
            landmark = p[20,69].astype(float)
            guides = landmark + np.array([[0.],[-3.],[3.]])*n[20,69]
            mask = s.copy()
            mask[15:26,64:75] = False
            if mask.sum()!=1479:
                raise ValueError('bad holdout mask')
            r = dict(group=group,patch=name)
            distances = {}
            with np.load(out/(name+'.npz')) as file:
                for m in MODES:
                    q = file[m]
                    if digest(q.tobytes())!=pins[idx][m]:
                        raise ValueError('changed mesh')
                    distances[m] = distance(guides,q)
                    z = score_surface(p.astype(float),n,v,v,s,q.astype(float),v,
                                      device='cpu',chunk=200,max_points=1)
                    wrong = (~z['covered']) | (np.abs(z['error'])>=SPACING/2)
                    if int(wrong[s].sum())!=int(base[idx][m+'_wrong']):
                        raise ValueError('full score mismatch')
                    r[m] = int(wrong[mask].sum())
            for j,k in enumerate(CONDITIONS):
                for m in MODES:
                    r[k+'_'+m+'_distance'] = float(distances[m][j])
                for tag,opts in [('two',('wide','pilot')),('three',MODES)]:
                    winner = min(opts,key=lambda m: distances[m][j])
                    r[k+'_'+tag] = winner
            results.append(r)
        print(group,len(results),flush=True)
    if len(results)!=98:
        raise ValueError('incomplete results')
    save(out/'guides.csv',results)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path)
    cli.add_argument('out',type=Path)
    a=cli.parse_args()
    run(a.work.resolve(), a.out.resolve())
