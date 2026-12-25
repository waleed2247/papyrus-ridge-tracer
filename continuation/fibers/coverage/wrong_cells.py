"""Replay the upstream PHerc0139 evaluator and retain the local error indicator on each target cell."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


def expected(root, upstream):
    sys.path.insert(0, str(root))
    from generate_cases import check_source, metadata

    pins = check_source(upstream)
    truth = metadata(upstream)
    ext = {k:v['case'] for k,v in truth.items() if v['case']['kind']=='extend'}
    with (root/'pairs.csv').open() as f:
        rows = list(csv.DictReader(f))
    if len(rows)!=28 or set(ext)!={r['case'] for r in rows}:
        raise ValueError('Expected all 28 extensions')
    return {r['case']:(ext[r['case']], r, pins['cases'][r['case']]) for r in rows}


def mask(result, s, spacing):
    e = result['error'][s]
    c = result['covered'][s]
    if not np.isfinite(e[c]).all() or not np.isfinite(spacing) or spacing<=0:
        raise ValueError('Undefined scored distance')
    return ~(c & (np.abs(e) < spacing/2))


def evaluate(cases, pred, out, spec):
    from generate_cases import digest
    from surfnet.eval.score import summary
    from surfnet.eval.score_gpu import score_surface

    info, pair, pin = spec
    name = info['name']
    n = info['case']['size']
    folder = cases / name
    if json.loads((folder/'case.json').read_text())!=info:
        raise ValueError(f'Incorrect metadata for {name}')
    with np.load(folder/'arrays.npz', allow_pickle=False) as z:
        if digest(z)!=pin:
            raise ValueError(f'Incorrect target hash for {name}')
        p, v, normals, k, s = (z[key] for key in ('P','V','N','K','S'))
    row, col = np.where(s)
    if (len(row)!=n*n or np.ptp(row)!=n-1 or np.ptp(col)!=n-1 or
            not np.allclose(np.linalg.norm(normals[s],axis=1),1,atol=1e-6)):
        raise ValueError(f'Invalid target for {name}')
    with np.load(pred/(name+'.npz'), allow_pickle=False) as z:
        q, valid = z['Q'], z['VQ']
    if (q.shape!=p.shape or q.dtype.kind!='f' or valid.shape!=v.shape or valid.dtype!=bool
            or not valid[k].all() or not np.array_equal(q[k],p[k])
            or not np.isfinite(q[valid]).all() or (valid & ~(k|s)).any()):
        raise ValueError(f'Invalid local surface for {name}')
    spacing = info['spacing_vox']
    result = score_surface(p.astype(float),normals.astype(float),v,k|s,s,
                           q.astype(float),valid,device='cpu',chunk=200,max_points=1)
    scores = summary(result,s,spacing)
    bad = mask(result,s,spacing).reshape(n,n)
    total = bad.size
    count = int(bad.sum())
    fraction = round(1-(total-count)/total,4)
    if (fraction!=scores['wrong_sheet'] or total!=int(pair['target_cells'])
            or round(fraction*100,2)!=float(pair['local_wrong_pct'])
            or int(fraction>0.1)!=int(pair['local_failed'])
            or round(scores['score']*100,2)!=float(pair['local_score'])):
        raise ValueError(f'Replay differs from pairs.csv on {name}')
    # Save only the requested square, keeping the exact row and column order of S.
    with (out/(name+'.npy')).open('xb') as f:
        np.save(f,bad,allow_pickle=False)
    return dict(case=name, size=n, cells=total, wrong_or_uncovered=count,
                uncovered=int((~result['covered'][s]).sum()),
                wrong_pct=round(fraction*100,2), score=round(scores['score']*100,2),
                mask_sha256=hashlib.sha256(bad.tobytes()).hexdigest())


def save_summary(path, rows):
    if len(rows)!=28 or sum(r['cells'] for r in rows)!=808000:
        raise ValueError('Incomplete PHerc0139 evaluation')
    with path.open('x',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(sorted(rows,key=lambda r:r['case']))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('upstream','cases','pred','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--jobs',type=int,default=1)
    a = p.parse_args()
    if a.jobs<1:
        p.error('jobs must be positive')
    specs = expected(Path(__file__).resolve().parents[2],a.upstream)
    sys.path.insert(0,str(a.upstream))
    import torch
    torch.set_num_threads(1)
    a.out.mkdir(parents=True,exist_ok=False)

    def run(spec):
        row = evaluate(a.cases,a.pred,a.out,spec)
        print(row['case'],row['wrong_or_uncovered'],row['cells'],flush=True)
        return row

    with ThreadPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(run,specs.values()))
    save_summary(a.out/'wrong_cells.csv',rows)


if __name__=='__main__':
    main()
