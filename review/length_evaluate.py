"""Frozen queues and geometry-only controls. Select all paths before opening skeletons."""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path
import tempfile

import numpy as np
from scipy.optimize import linear_sum_assignment

from benchmark_windows import cohort
from center_inputs import HASHES, INDEX, ROOT, parse_nml, verify
from evaluate import load_fiber_target, matches, reference
from fetch_ct import load_ct
from local_windows import save_subset
from recenter import candidates
from reproduce import digest
from scan_windows import scan, rank, propose
from to_nml import packed_mask

CALIPER = .05


def geometry(p):
    return float(np.linalg.norm(p[-1]-p[0])), float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())


def pair_geometry(chosen, options, lengths, mode, baseline):
    """Maximize cardinality, minimize summed relative arc and span error. No outcomes."""
    used = {q.label for q in chosen}
    if mode == 'unused':
        options = [q for q in options if q.label not in used]
    elif mode == 'baseline_crop':
        old_seeds = {q.seed for q in baseline}
        options = [q for q in options if q.seed in old_seeds]
    elif mode == 'same_parent':
        options = [q for q in options if q.label in used]
    else:
        raise ValueError('Unknown control')
    if not options:
        return []
    labels = sorted({q.label for q in options})
    col = {label:j for j,label in enumerate(labels)}
    n = len(chosen)
    cost = np.full((n,len(labels)+n),np.inf)
    cost[:,len(labels):] = n+1
    best = {}
    metrics = np.asarray([lengths[q] for q in options])
    for i,q in enumerate(chosen):
        error = abs(metrics/lengths[q]-1)
        for j in np.flatnonzero((error <= CALIPER+1e-12).all(1)):
            alt = options[j]
            if mode == 'same_parent' and (alt.seed != q.seed or alt == q):
                continue
            k = col[alt.label]
            val = error[j].sum()
            if val < cost[i,k]:
                cost[i,k] = val
                best[i,k] = alt
    ii,jj = linear_sum_assignment(cost)
    return [(int(i)+1,best[i,j]) for i,j in zip(ii,jj) if j<len(labels)]


def prepare(name, detector, gt, ct_dir, cache):
    cube = gt/'data'/('fibers_'+name)
    for f in ('mask.npz','meta.json'):
        verify(cube/f,INDEX[name]['inputs'][f])
    meta = json.loads((cube/'meta.json').read_text())
    path = cache/(name+'.nml')
    if detector == 'native':
        verify(path,HASHES[name])
    seeds = parse_nml(path,origin_zyx=tuple(meta['origin_zyx']))
    mask = packed_mask(cube/'mask.npz',tuple(meta['shape'])).view('u1')
    ct = load_ct(ct_dir,name)
    options = scan(seeds,mask,ct)
    full = rank([q for q in options if q.whole],50)
    windows = rank(options,50)
    if detector == 'native':
        old = json.loads((ROOT/'scores/profiles.json').read_text())[name]['methods']['ct']['order']
        if [q.seed for q in full]!=old:
            raise ValueError('Published whole order mismatch')
    lengths = {}
    for q in options:
        p = seeds.fibers[q.seed-1].coords[q.start:q.stop]
        lengths[q] = np.array(geometry(p))
    plan = [('whole',0,i,q) for i,q in enumerate(full,1)]
    plan += [('scan',0,i,q) for i,q in enumerate(windows,1)]
    parents = {q.seed:q for q in options if q.whole}
    plan += [('parent',0,i,parents[q.seed]) for i,q in enumerate(windows,1) if q.seed in parents]
    # On S5 the two detectors have different supplies. Match the native capacity as well.
    budgets = [10,50]
    if detector == 'three' and INDEX[name]['split']=='held_out':
        with (ROOT/'scores/windows.csv').open(newline='') as stream:
            cap = next(int(r['scan_n']) for r in csv.DictReader(stream)
                       if r['cube']==name and r['budget']=='50')
        if cap < 50:
            budgets.append(cap)
    for n in budgets:
        for mode in ('baseline_crop','same_parent','unused'):
            pairs = pair_geometry(windows[:n],options,lengths,mode,full[:n])
            plan += [(mode,n,i,q) for i,q in pairs]
    paths = {}
    for method,budget,i,q in plan:
        key = (q,method in ('whole','parent'))
        if key in paths:
            continue
        f = seeds.fibers[q.seed-1]
        if method in ('whole','parent'):
            coords = candidates(f.coords,mask,ct)['combined']
        else:
            coords,_ = propose(q,seeds,mask,ct)
        edges = np.column_stack((np.arange(len(coords)-1),np.arange(1,len(coords))))
        paths[key] = replace(f,coords=coords,edges=edges,node_ids=f.node_ids[q.start:q.stop])
    with tempfile.TemporaryDirectory() as tmp:
        nml = Path(tmp)/'windows.nml'
        save_subset(path,nml,seeds,windows)
        exported = digest(nml)
    return plan, paths, lengths, digest(path), exported


def assess(name,detector,gt,ct_dir,cache):
    plan, paths, lengths, source_hash, selected_hash = prepare(name,detector,gt,ct_dir,cache)
    cube = gt/'data'/('fibers_'+name)
    verify(cube/'skeleton.npz',INDEX[name]['inputs']['skeleton.npz'])
    truth, mask, _ = load_fiber_target(cube)
    tree, ids = reference(truth,mask.shape)
    del mask
    hits = {}
    for key, path in paths.items():
        result = matches(tree,ids,path)
        label = int(ids[tree.query(path.coords[0])[1]]) if result['both90_at4'] else -1
        span, arc = geometry(path.coords)
        hits[key] = dict(span=round(span,6),arc=round(arc,6),
                         strict=result['both90_at2'],wide=result['both90_at4'],reference_id=label)
    rows = []
    for method,budget,i,q in plan:
        span,arc = lengths[q]
        rows.append(dict(cube=name,cohort=cohort(name),detector=detector,method=method,
                         budget=budget,rank=i,seed=q.seed,label=q.label,start=q.start,stop=q.stop,
                         integer_span=round(float(span),6),integer_arc=round(float(arc),6),
                         **hits[q,method in ('whole','parent')]))
    return rows,source_hash,selected_hash


def validate(name,detector,rows,selected_hash):
    def read(file):
        with (ROOT/'scores'/file).open(newline='') as stream:
            return [r for r in csv.DictReader(stream) if r['cube']==name]
    if detector=='native':
        expected = read('windows.csv')
    elif name.endswith('_512'):
        expected = read('axis_large.csv')
    else:
        expected = read('axis_windows.csv')
    for method in ('whole','scan'):
        for n in (10,50):
            subset = [r for r in rows if r['method']==method and r['rank']<=n]
            if detector=='native':
                row = next(r for r in expected if int(r['budget'])==n)
                term = 'base' if method in ('whole','parent') else 'scan'
                old = [int(row[term+str(radius)]) for radius in (2,4)]
                size = int(row['full_n' if method in ('whole','parent') else 'scan_n'])
                total = float(row[term+'_span'])
            elif name.endswith('_512'):
                if method in ('whole','parent'):
                    continue
                row = next(r for r in expected if int(r['n'])==n)
                if row['exported_sha256']!=selected_hash:
                    raise ValueError('Window NML fingerprint mismatch')
                old = [int(row['hits'+str(radius)]) for radius in (2,4)]
                size = n
                total = float(row['span'])
            elif expected:
                row = next(r for r in expected if r['method']==method and r['detector']==detector
                           and r['budget']==('ten' if n==10 else 'fifty'))
                old = [int(row['hits'+str(radius)]) for radius in (2,4)]
                size = int(row['n'])
                total = float(row['span'])
            else:
                continue
            if (len(subset)!=size or [sum(r[k] for r in subset) for k in ('strict','wide')]!=old
                    or abs(sum(r['integer_span'] for r in subset)-total)>.0001):
                raise ValueError(f'Published score mismatch in {name}, {method}, {n}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('gt','ct','cache','out'):
        p.add_argument(arg,type=Path)
    p.add_argument('detector',choices=('native','three'))
    p.add_argument('cubes', nargs='*')
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    names = [n for n in sorted(INDEX) if args.detector=='native' or n.startswith('s5_')]
    for name in args.cubes or names:
        if name not in names:
            raise ValueError('Unknown cube')
        path = args.out / (args.detector+'_'+name+'.csv')
        rows,source,selected = assess(name,args.detector,args.gt,args.ct,args.cache)
        validate(name,args.detector,rows,selected)
        with path.open('x',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        print(args.detector,name,source,selected,flush=True)


if __name__=='__main__':
    main()
