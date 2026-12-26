"""Measure each proposal after the priority order is published. No tuning."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

import numpy as np
from policy import HERE, JOINT, MODES, CONDITIONS, load, write, meshes, queue
from area import weights, measure, denominator
from replay import ROOT, GROUPS, references, digest, SPACING
from guide import distance


def run(work, pred, out, new):
    import torch
    torch.set_num_threads(1)
    expected = json.loads((ROOT/'benchmark_pins.json').read_bytes())['files']
    for f in ('surfnet/common/geometry.py','surfnet/eval/score_gpu.py','surfnet/infer/surface.py'):
        if digest((work/'solver'/f).read_bytes())!=expected[f]:
            raise ValueError('changed scorer')
    sys.path.insert(0,str(work/'solver'))
    from surfnet.eval.score_gpu import score_surface
    from surfnet.infer.surface import normals
    pin=HERE/'fits43.csv' if new else JOINT/'predictions.csv'
    if pin.read_bytes()!=(pred/'predictions.csv').read_bytes():
        raise ValueError('unexpected forecast manifest')
    if new and (work/'f/manifest.csv').read_bytes()!=(HERE/'fresh.csv').read_bytes():
        raise ValueError('unexpected test manifest')
    configs = [(43,{'f'})] if new else [(24,{'g'}),(74,{'a45','a55','n','l'})]
    for size,groups in configs:
        q = queue(pred,[r for r in load(pin) if r['group'] in groups])
        if len(q)!=size or [{k:str(v) for k,v in r.items()} for r in q]!=load(HERE/f'queue{size}.csv'):
            raise ValueError('changed priority')
    pins={r['patch']:r for r in load(pin)}
    if not new:
        prior={r['patch']:r for r in load(JOINT/'guides.csv')}
    results=[]
    for group in (['f'] if new else [g[0] for g in GROUPS]):
        for name,p,v,s in references(work/group):
            r=pins[name]
            if r['group']!=group or p.shape!=(40,80,3) or s.sum()!=1600:
                raise ValueError('case mismatch')
            q=meshes(pred,r)
            if not np.array_equal(q['wide'][:,:40],p[:,:40]):
                raise ValueError('wrong starting strip')
            n=normals(torch.tensor(p,dtype=torch.float64),torch.tensor(v),None).numpy()
            if not np.allclose(np.linalg.norm(n,axis=-1),1):
                raise ValueError('invalid normals')
            guides=p[20,69].astype(float)+np.array([[0.],[-3.],[3.]])*n[20,69]
            w=weights(p)
            data=dict(group=group,patch=name,eligible=denominator(w))
            for mode in MODES:
                z=score_surface(p.astype(float),n,v,v,s,q[mode].astype(float),v,
                                device='cpu',chunk=200,max_points=1)
                cov=z['covered'][s]
                err=np.abs(z['error'][s])
                if not np.isfinite(err[cov]).all():
                    raise ValueError('invalid score')
                bad=((~cov)|(err>=SPACING/2)).reshape(40,40)
                area,count=measure(w,bad)
                if not new and int(prior[name][mode])!=count:
                    raise ValueError('different masked score')
                data[mode+'_area']=area
                data[mode+'_bad']=count
                for k,d in zip(CONDITIONS,distance(guides,q[mode]),strict=True):
                    key=k+'_'+mode+'_distance'
                    if not new and float(prior[name][key])!=float(d):
                        raise ValueError('different guide distance')
                    data[key]=float(d)
            results.append(data)
        print(group,len(results),flush=True)
    if len(results)!=len(pins) or {r['patch'] for r in results}!=set(pins):
        raise ValueError('incomplete output')
    write(out,results)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path)
    cli.add_argument('pred',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--new',action='store_true')
    a=cli.parse_args()
    run(a.work.resolve(),a.pred.resolve(),a.out,a.new)
