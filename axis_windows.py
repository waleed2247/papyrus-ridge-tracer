"""Post hoc 2 × 3 comparison on the two 256³ held-out S5 cubes. Run from repo root."""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

sys.path[:0] = [str(Path.cwd()), str(Path.cwd()/'review')]
import axis_diagnostic as axis
from scan_windows import scan, rank, propose


CASES = ('s5_13497_01497_02497_256', 's5_16997_03997_04497_256')


def combine(native, extra, first, second, labels):
    """Retain native choices and give each extra parent one modal native label."""
    offset = len(first.fibers)
    def identity(q, seeds):
        xyz = seeds.fibers[q.seed-1].coords[q.start:q.stop]
        return min(xyz.tobytes(),xyz[::-1].tobytes())
    seen = {identity(q,first) for q in native}
    pool = list(native)
    mapping = {}
    for q in extra:
        key = identity(q,second)
        if key in seen:
            continue
        seen.add(key)
        if q.seed not in mapping:
            f = second.fibers[q.seed-1]
            voxel = np.rint(axis.sample(f.coords,f.edges)).astype(int)
            ids = labels[tuple(voxel.T)]
            if np.any(ids<=0):
                raise ValueError('Three-axis parent left original foreground')
            mapping[q.seed] = int(np.bincount(ids).argmax())
        pool.append(replace(q,seed=offset+q.seed,label=mapping[q.seed]))
    return pool


def diagnostic(name, gt, ct_dir):
    cube = gt/'data'/('fibers_'+name)
    for f in ('mask.npz','meta.json'):
        axis.verify(cube/f,axis.INDEX[name]['inputs'][f])
    ct = axis.load_ct(ct_dir,name)
    mask = axis.tracer.load_mask(cube/'mask.npz')
    origin = tuple(json.loads((cube/'meta.json').read_text())['origin_zyx'])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        native, labels = axis.run(name,folder,cube,ct,mask,False)
        extra, other = axis.run(name,folder,cube,ct,mask,True)
        del other
        first = axis.parse_nml(folder/'original.nml',origin_zyx=origin)
        second = axis.parse_nml(folder/'three.nml',origin_zyx=origin)
    merged = axis.merged(native,extra,labels)
    records = {'native':native,'three':extra,'union':merged}
    whole = {tag:axis.queue(pool) for tag,pool in records.items()}
    if whole['native'] != json.loads((axis.ROOT/'scores/profiles.json').read_text())[name]['methods']['ct']['order']:
        raise ValueError('Unexpected native complete-path order')
    a,b = scan(first,mask.view('u1'),ct), scan(second,mask.view('u1'),ct)
    options = {'native':a,'three':b,'union':combine(a,b,first,second,labels)}
    chosen = {tag:rank(pool,50) for tag,pool in options.items()}
    combined = replace(first,fibers=list(first.fibers)+list(second.fibers))
    sources = {'native':first,'three':second,'union':combined}
    # Coherent source IDs for added three-axis paths start after the native export.
    for tag in records:
        if len({q.label for q in options[tag]}) < len({q['label'] for q in records[tag].values()}):
            raise ValueError('Window proposal pool lost a whole-path competitor')
        if tag!='union' and [q.seed for q in rank([q for q in options[tag] if q.whole],50)] != whole[tag]:
            raise ValueError('Full-path rank changed')
    native_n = len(whole['native'])
    if min(map(len, list(chosen.values())+list(whole.values()))) < native_n:
        raise ValueError('Cannot compare equal prefixes')
    predictions = {}
    for tag, pool in records.items():
        predictions[tag,'whole'] = [(pool[k]['adjusted'],pool[k]['label'],pool[k]['span'],False)
                                     for k in whole[tag]]
        rows = []
        for q in chosen[tag]:
            coords,_ = propose(q,sources[tag],mask.view('u1'),ct)
            f = sources[tag].fibers[q.seed-1]
            edges = np.column_stack([np.arange(len(coords)-1),np.arange(1,len(coords))])
            sub = replace(f,coords=coords,edges=edges,node_ids=f.node_ids[q.start:q.stop])
            rows.append((sub,q.label,q.span,not q.whole))
        predictions[tag,'scan'] = rows
    # Selection, native counts and all proposed coordinates precede annotation access.
    axis.verify(cube/'skeleton.npz',axis.INDEX[name]['inputs']['skeleton.npz'])
    gt_skeleton,original,_ = axis.load_fiber_target(cube)
    if not np.array_equal(mask,original):
        raise ValueError('Unexpected mask')
    tree,ids = axis.reference(gt_skeleton,mask.shape)
    for (tag,method),picks in predictions.items():
        scored = []
        for f,label,span,cropped in picks:
            result = axis.matches(tree,ids,f)
            who = int(ids[tree.query(f.coords[0])[1]])
            scored.append(dict(**result,gt=who,label=label,span=span,cropped=cropped))
        for budget,count in [('ten',10),('native_count',native_n),('fifty',50)]:
            subset = scored[:count]
            if len({r['label'] for r in subset}) != len(subset):
                raise ValueError('Repeated label')
            row = dict(cube=name,detector=tag,method=method,budget=budget,n=len(subset),
                       candidates=len(records[tag] if method=='whole' else options[tag]),
                       cropped=sum(r['cropped'] for r in subset),
                       span=round(sum(r['span'] for r in subset),4))
            for r in (2,4):
                hits = [s for s in subset if s[f'both90_at{r}']]
                row[f'hits{r}']=len(hits)
                row[f'fibers{r}']=len({s['gt'] for s in hits})
                row[f'hit_span{r}']=round(sum(s['span'] for s in hits),4)
            yield row


def verify_controls(rows):
    """Check all whole-path and native-window controls against their own reruns."""
    with (axis.ROOT/'axis_results.csv').open(newline='') as f:
        axes = {(q['cube'],q['method'],q['section'],q['radius']):q
                for q in csv.DictReader(f)}
    with (axis.ROOT/'scores/windows.csv').open(newline='') as f:
        windows = {(q['cube'],q['budget']):q for q in csv.DictReader(f)}
    for row in rows:
        if row['method']=='whole':
            section = 'matched' if row['budget']=='native_count' else row['budget']
            for r in ('2','4'):
                old = axes[row['cube'],row['detector'],section,r]
                if (row['n']!=int(old['n']) or row['hits'+r]!=int(old['hits'])
                        or row['fibers'+r]!=int(old['fibers'])):
                    raise ValueError('Whole-path control mismatch')
        elif row['detector']=='native':
            n = '10' if row['budget']=='ten' else '50'
            old = windows[row['cube'],n]
            if (row['n']!=int(old['scan_n']) or row['hits2']!=int(old['scan2'])
                    or row['hits4']!=int(old['scan4'])):
                raise ValueError('Native window control mismatch')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('gt','ct','out'):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    with a.out.open('x',newline='') as stream:
        for i,name in enumerate(CASES):
            rows=list(diagnostic(name,a.gt,a.ct))
            verify_controls(rows)
            if i==0:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader()
            writer.writerows(rows)
            stream.flush()
            print(name,'complete',flush=True)


if __name__=='__main__':
    main()
