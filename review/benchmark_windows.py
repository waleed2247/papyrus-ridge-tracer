"""Evaluate a fixed window scan with the published queue and span controls."""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from scan_windows import INDEX, ROOT, load, propose, rank, scan, verify
from evaluate import load_fiber_target, matches, reference
from recenter import candidates


def control(selected, options):
    """Minimum span error for maximum coverage, one unused ID per matched path."""
    used = {s.label for s in selected}
    labels = sorted({q.label for q in options}-used)
    col = {k:j for j,k in enumerate(labels)}
    n = len(selected)
    cost = np.full((n,len(labels)+n),np.inf)
    cost[:,len(labels):] = n+1
    best = {}
    for i,p in enumerate(selected):
        for q in options:
            if q.label in used:
                continue
            error = abs(q.span-p.span)/p.span
            j = col[q.label]
            if error <= .10 and error < cost[i,j]:
                cost[i,j] = error
                best[i,j] = q
    rows,cols = linear_sum_assignment(cost)
    return [(selected[i],best[i,j]) for i,j in zip(rows,cols) if j<len(labels)]


def within_seed(selected, options):
    """Counterfactual crop on the same parent, chosen without any scores."""
    pairs=[]
    for q in selected:
        alternatives=[v for v in options if v.seed==q.seed and v!=q
                      and abs(q.span-v.span)<=.10*q.span]
        if alternatives:
            v=min(alternatives,key=lambda v:(abs(q.span-v.span),
                   -abs((q.start+q.stop)-(v.start+v.stop)),v.start,v.stop))
            pairs.append((q,v))
    return pairs


def cohort(name):
    info=INDEX[name]
    split='dev' if info['archive_stage']=='development' else info['split']
    return f"{name[:2]}_{info['side']}_{split}"


def evaluate(name,gt,ct_dir,nml_dir):
    seeds,mask,ct = load(name,gt,ct_dir,nml_dir)
    options = scan(seeds,mask,ct)
    originals = [q for q in options if q.whole]
    published = rank(originals,50)
    scan_top = rank(options,50)
    pairs = {n:control(scan_top[:n],options) for n in (10,50)}
    same = {n:within_seed(scan_top[:n],options) for n in (10,50)}
    if len(published)>len(scan_top):
        raise ValueError('Lost an original candidate ID')
    if len({q.seed for q in published})!=len(published):
        raise ValueError('duplicate seeds')
    expected=json.loads((ROOT/'scores/profiles.json').read_text())[name]
    if (len(originals)!=expected['eligible']
            or [q.seed for q in published]!=expected['methods']['ct']['order']):
        raise ValueError('Original queue did not reproduce')
    # Selection, controls, identifiers, and candidate geometry are fixed before evaluation.
    cube=gt/'data'/('fibers_'+name)
    verify(cube/'skeleton.npz',INDEX[name]['inputs']['skeleton.npz'])
    annotations,original_mask,_=load_fiber_target(cube)
    if not np.array_equal(original_mask,mask):
        raise ValueError('Target mask mismatch')
    del original_mask
    tree,ids=reference(annotations,mask.shape)
    cache={}
    def metrics(q,method):
        if (q,method) in cache:
            return cache[q,method]
        source=seeds.fibers[q.seed-1]
        p=source.coords[q.start:q.stop]
        reset=False
        if method=='published':
            p=candidates(p,mask,ct)['combined']
        elif method=='proposed':
            p,reset=propose(q,seeds,mask,ct)
        elif method!='integer':
            raise ValueError('unknown geometry')
        edges=np.column_stack((np.arange(len(p)-1),np.arange(1,len(p))))
        result=matches(tree,ids,replace(source,coords=p,edges=edges))
        result.update(reset=int(reset),actual_span=float(np.linalg.norm(p[-1]-p[0])))
        cache[q,method]=result
        return result
    frozen=json.loads((ROOT/'scores/priority.json').read_text())[name]
    rows=[]
    for n,key in [(10,'ten'),(50,'fifty')]:
        chosen=scan_top[:n]
        old=published[:n]
        paired=[u for u,v in pairs[n]]
        alternatives=[v for u,v in pairs[n]]
        parents=[q for q,v in same[n]]
        substitute=[v for q,v in same[n]]
        rec=dict(cube=name,cohort=cohort(name),budget=n,
                 full_paths=len(originals),scanned_paths=len(options),
                 full_ids=len({q.label for q in originals}),scanned_ids=len({q.label for q in options}),
                 full_n=len(old),scan_n=len(chosen),cropped=sum(not q.whole for q in chosen),
                 retained_ids=len({q.label for q in chosen}&{q.label for q in old}),
                 paired_n=len(paired),within_n=len(parents),
                 worst_span_mismatch=round(max((abs(x.span-y.span)/x.span for x,y in pairs[n]),default=0),6))
        for tag,queue,method in [('base',old,'published'),('scan',chosen,'proposed'),
                                 ('matched',paired,'proposed'),('control',alternatives,'proposed'),
                                 ('within',parents,'proposed'),('alternate',substitute,'proposed'),
                                 ('integer',chosen,'integer')]:
            measured=[metrics(q,method) for q in queue]
            rec[tag+'_span']=round(sum(q.span for q in queue),5)
            if tag in ('base','scan'):
                rec[tag+'_actual_span']=round(sum(r['actual_span'] for r in measured),5)
            for r in (2,4):
                field=f'both90_at{r}'
                rec[tag+str(r)]=sum(m[field] for m in measured)
                if tag=='base' and rec[tag+str(r)]!=frozen[key][field]['count']:
                    raise ValueError('Baseline count mismatch')
                if tag in ('scan','base'):
                    rec[tag+str(r)+'_hit_span']=round(sum(q.span*m[field] for q,m in zip(queue,measured)),5)
        for tag,comp in [('across',pairs[n]),('same',same[n])]:
            outcomes=[(metrics(q,'proposed')['both90_at2'],metrics(v,'proposed')['both90_at2'])
                      for q,v in comp]
            rec[tag+'_win2']=outcomes.count((1,0))
            rec[tag+'_loss2']=outcomes.count((0,1))
        rec['reset_count']=sum(metrics(q,'proposed')['reset'] for q in chosen)
        rows.append(rec)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('gt',type=Path)
    p.add_argument('ct',type=Path)
    p.add_argument('nml',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('split',choices=('development','other','all'))
    args=p.parse_args()
    with args.out.open('x',newline='') as stream:
        writer=None
        for name in sorted(INDEX):
            dev=INDEX[name]['archive_stage']=='development'
            if args.split!='all' and (args.split=='development')!=dev:
                continue
            rows=evaluate(name,args.gt,args.ct,args.nml)
            if writer is None:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader()
            writer.writerows(rows)
            stream.flush()
            print(name,'strict',[(q['base2'],q['scan2']) for q in rows],flush=True)


if __name__=='__main__':
    main()
