"""Score predicted Q,VQ files with the upstream CPU evaluator. Compare only matched cases."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

import numpy as np
from generate_cases import digest, metadata, check_source

PUBLISHED = {"G": "GrowPatch", "GF4CmedK": "GrowPatch → SurfNet", "S5": "SurfNet",
             "E": "Thin plate", "RF": "Recto local", "RFS": "Recto local + fiber"}


def published(root):
    base = metadata(root)
    for line in (root/'docs/results/scores_recto.jsonl').read_text().splitlines():
        row = json.loads(line)
        name = row['case']['name']
        if any(row['case'][k] != v for k, v in base[name]['case'].items() if k != 'methods'):
            raise ValueError(f'recto metadata mismatch for {name}')
        base[name]['methods'].update(row['methods'])
    for name, item in base.items():
        if not PUBLISHED.keys() <= item['methods'].keys():
            raise ValueError(f'missing published comparisons for {name}')
    return base


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(a, row, pins):
    from surfnet.eval.score import summary
    from surfnet.eval.score_gpu import score_surface

    c = row['case']
    name = c['name']
    target = a.cases / name / 'arrays.npz'
    pred = a.pred / (name+'.npz')
    cache = a.out / 'cache' / (name+'.json')
    if json.loads((target.parent/'case.json').read_text()) != c:
        raise ValueError(f'metadata differs for {name}')
    with np.load(target, allow_pickle=False) as data:
        z = {k: data[k] for k in ('P','N','V','S','K')}
    if digest(z) != pins['cases'][name]:
        raise ValueError(f'reference hash differs for {name}')
    K, S = z['K'], z['S']
    if not np.isfinite(z['N']).all() or not np.allclose(np.linalg.norm(z['N'][S],axis=-1),1,atol=1e-6):
        raise ValueError(f'invalid reference normals for {name}')
    with np.load(pred, allow_pickle=False) as data:
        Q, VQ = data['Q'], data['VQ']
    if (Q.shape != z['P'].shape or VQ.shape != S.shape or Q.dtype.kind != 'f' or
            VQ.dtype != bool or not np.isfinite(Q[VQ]).all() or np.any(VQ & ~(K|S))):
        raise ValueError(f'invalid prediction grid for {name}')
    if not VQ[K].all() or not np.allclose(Q[K], z['P'][K], rtol=0, atol=1e-4):
        raise ValueError(f'approved cells missing or changed for {name}')
    inputs = dict(prediction=sha(pred), truth=sha(target), commit=pins['commit'], chunk=a.chunk)
    if cache.exists():
        saved = json.loads(cache.read_text())
        if saved['inputs'] != inputs:
            raise ValueError(f'cached inputs changed for {name}, use a fresh output directory')
        return saved['metrics']
    start = time.monotonic()
    # max_points applies only to the reverse distance, unused by summary().
    result = score_surface(z['P'].astype(float), z['N'].astype(float), z['V'], S|K, S,
                           Q.astype(float), VQ, device='cpu', chunk=a.chunk, max_points=1)
    metrics = summary(result, S, c['spacing_vox'])
    tmp = cache.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(inputs=inputs,metrics=metrics),allow_nan=False)+'\n')
    tmp.replace(cache)
    print(name, f"{100*metrics['score']:.2f}", f"{time.monotonic()-start:.1f}s", flush=True)
    return metrics


def save(out, names, rows, results):
    pairs = []
    for name, measured in zip(names, results, strict=True):
        c = rows[name]['case']
        pair = dict(case=name, winding=c['surface'], location=c['location'], kind=c['kind'],
                    layout=c['case']['layout'], known=c['case']['known'], size=c['case']['size'],
                    target_cells=c['target_cells'])
        for key in ('local', *PUBLISHED):
            value = measured if key == 'local' else rows[name]['methods'][key]
            prefix = 'local' if key == 'local' else 'published_'+key
            pair[prefix+'_score'] = round(value['score']*100, 2)
            pair[prefix+'_wrong_pct'] = round(value['wrong_sheet']*100, 2)
            pair[prefix+'_failed'] = int(value['wrong_sheet'] > .1)
            if key != 'local':
                pair['delta_vs_'+key] = round(pair['local_score'] - pair[prefix+'_score'],2)
        pairs.append(pair)
    with (out/'pairs.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(pairs[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(pairs)
    locs = len({(p['winding'], p['location']) for p in pairs})
    mean = lambda k: statistics.mean(p[k] for p in pairs)
    total = lambda k: sum(p[k] for p in pairs)
    group = "all 28 extension cases" if len(pairs)==28 and all(p['kind']=='extend' for p in pairs) else f"{len(pairs)} of 80 cases"
    lines = [f"# PHerc0139 comparison on {group}", "",
             f"Each matched case has equal weight. They cover {locs} winding locations.",
             "Only the local prediction was scored here. The other results come from the upstream score tables.",
             "A failure means more than 10% of the target area is uncovered or at least half a winding away.",
             "Differences are local minus published. Cases at the same location reuse CT and geometry.", "",
             "| Source | Score | Failures | Difference | Better / tied / worse | Failures avoided / introduced |",
             "|---|---:|---:|---:|---:|---:|",
             f"| Local prediction | {mean('local_score'):.4f} | {total('local_failed')} | — | — | — |"]
    for key, label in PUBLISHED.items():
        pr = 'published_'+key
        delta = [p['delta_vs_'+key] for p in pairs]
        wins = sum(d>0 for d in delta)
        losses = sum(d<0 for d in delta)
        fail = [p[pr+'_failed'] - p['local_failed'] for p in pairs]
        lines.append(f"| Published {label} | {mean(pr+'_score'):.4f} | {total(pr+'_failed')} | "
                     f"{statistics.mean(delta):+.4f} | {wins} / {delta.count(0)} / {losses} | "
                     f"{fail.count(1)} / {fail.count(-1)} |")
    lines += ["", "[Paired values](pairs.csv) · [Published scores](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/docs/results)"]
    if len(pairs)<80:
        lines += ["", "This subset cannot establish performance on the full benchmark."]
    report = '\n'.join(lines)+'\n'
    (out/'summary.md').write_text(report)
    print(report)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for field in ('upstream','cases','pred','out'):
        p.add_argument(field,type=Path)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--chunk',type=int,default=512)
    required = p.add_mutually_exclusive_group()
    required.add_argument('--require-all',action='store_true')
    required.add_argument('--require-extensions',action='store_true')
    a = p.parse_args()
    if min(a.jobs,a.chunk)<1:
        p.error('jobs and chunk must be positive')
    pins = check_source(a.upstream)
    sys.path.insert(0, str(a.upstream))
    import torch
    torch.set_num_threads(1)
    rows = published(a.upstream)
    names = sorted(path.stem for path in a.pred.glob('*.npz'))
    if not names or not set(names) <= rows.keys():
        p.error('expected one or more predictions named after benchmark cases')
    if a.require_all and len(names)!=80:
        p.error('expected all 80 predictions')
    if a.require_extensions:
        extensions = {n for n, r in rows.items() if r['case']['kind']=='extend'}
        if len(extensions)!=28 or set(names)!=extensions:
            p.error('expected exactly all 28 extension predictions')
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'cache').mkdir(exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        scores = list(pool.map(lambda name: evaluate(a,rows[name],pins),names))
    save(a.out,names,rows,scores)
