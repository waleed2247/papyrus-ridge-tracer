"""Summarize the per-cube length records without loading any raw cubes or scans."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np


MEASURES = ('span','arc','integer_span','integer_arc')
BINS = (0,50,60,75,100,150,250,float('inf'))
S5 = ('s5_256_held_out','s5_512_cross_scroll')


def read(path):
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for r in rows:
        for k in ('budget','rank','seed','label','start','stop','strict','wide','reference_id'):
            r[k] = int(r[k])
        for k in MEASURES:
            r[k] = float(r[k])
        if (not all(np.isfinite(r[k]) and r[k]>0 for k in MEASURES)
                or r['integer_span']<50 or r['arc']+1e-6 < r['span']
                or r['integer_arc']+1e-6 < r['integer_span']
                or not 0 <= r['strict'] <= r['wide'] <= 1):
            raise ValueError('Invalid measurement')
    return rows


def write(path, rows):
    with path.open('x',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def total(rows,metric):
    return round(sum((r[metric] for r in rows),0.),4)


def summary(rows):
    hits = [r for r in rows if r['strict']]
    out = dict(n=len(rows),strict=len(hits),wide=sum(r['wide'] for r in rows),
               distinct_strict=len({(r['cube'],r['reference_id']) for r in hits}))
    for key in MEASURES:
        for prefix, population in [('',rows),('hit_',hits)]:
            col = prefix+key
            vals = [r[key] for r in population]
            out[col+'_sum'] = total(population,key)
            out[col+'_mean'] = round(float(np.mean(vals)),4) if vals else ''
            for p in (0,10,25,50,75,90,100):
                out[col+'_p'+str(p)] = round(float(np.percentile(vals,p)),4) if vals else ''
    return out


def pair_table(pairs):
    q = [x for x,y in pairs]
    c = [y for x,y in pairs]
    result = dict(n=len(q),selected_strict=sum(x['strict'] for x in q),
                  alternate_strict=sum(y['strict'] for y in c),
                  gained=sum(x['strict']>y['strict'] for x,y in pairs),
                  lost=sum(x['strict']<y['strict'] for x,y in pairs),
                  same_range=sum(all(x[k]==y[k] for k in ('seed','start','stop')) for x,y in pairs))
    for k in ('span','arc'):
        result['selected_'+k] = total(q,k)
        result['alternate_'+k] = total(c,k)
        result['selected_strict_'+k] = total([r for r in q if r['strict']],k)
        result['alternate_strict_'+k] = total([r for r in c if r['strict']],k)
    for k in MEASURES:
        result['max_relative_'+k+'_error'] = round(max(abs(x[k]-y[k])/x[k] for x,y in pairs),6) if q else ''
    return result


def collect(root, partial=False):
    files = sorted(root.glob('*.csv'))
    data = {}
    for path in files:
        rows = read(path)
        key = (rows[0]['cohort'],rows[0]['detector'],rows[0]['cube'])
        if key in data or any((r['cohort'],r['detector'],r['cube'])!=key for r in rows):
            raise ValueError('Invalid cube key')
        data[key]=rows
    native = {name for c,d,name in data if d=='native'}
    three = {name for c,d,name in data if d=='three'}
    if not partial and (len(native)!=21 or len(three)!=8 or {n for n in native if n.startswith('s5_')}!=three):
        raise ValueError('Require 21 native and 8 Scroll 5 three-axis runs')
    return data


def assemble(data):
    groups = defaultdict(list)
    controls = defaultdict(list)
    paths = []
    for (cohort,detector,name),rows in data.items():
        paths.extend(r for r in rows if r['method'] in ('whole','scan'))
        limits = [('10',10),('50',50)]
        if cohort == 's5_256_held_out':
            cap = sum(r['method']=='scan' for r in data[cohort,'native',name])
            limits.append(('equal',cap))
        for budget,n in limits:
            key = (cohort,detector,budget)
            for method in ('whole','scan'):
                subset = [r for r in rows if r['method']==method and r['rank']<=n]
                if len({r['label'] for r in subset})!=len(subset):
                    raise ValueError('Duplicate label')
                groups[key+(method,)].extend(subset)
            selected = {r['rank']:r for r in rows if r['method']=='scan' and r['rank']<=n}
            parent = {r['rank']:r for r in rows if r['method']=='parent' and r['rank']<=n}
            if set(parent)!=set(selected):
                raise ValueError('Require a full parent for every selected crop in this benchmark')
            cap = 50 if budget=='equal' and detector=='native' else n
            for tag in ('baseline_crop','same_parent','unused','parent'):
                paired = []
                for r in rows:
                    if r['method']!=tag or r['budget'] not in (0,cap) or r['rank']>n:
                        continue
                    s = selected[r['rank']]
                    if tag!='parent' and any(abs(r[k]/s[k]-1)>.050001 for k in ('integer_span','integer_arc')):
                        raise ValueError('Caliper failure')
                    if tag in ('same_parent','parent') and s['seed']!=r['seed']:
                        raise ValueError('Parent mismatch')
                    if tag=='unused' and r['label'] in {v['label'] for v in selected.values()}:
                        raise ValueError('Reused ID in unused-label control')
                    paired.append((s,r))
                if len({r['rank'] for s,r in paired})!=len(paired) or len({r['label'] for s,r in paired})!=len(paired):
                    raise ValueError('Not one-to-one')
                controls[key+(tag,)].extend(paired)
                if tag=='same_parent':
                    controls[key+('failed_parent',)].extend(
                        (s,r) for s,r in paired if not parent[s['rank']]['strict'])
    return groups, controls, paths


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('runs',type=Path)
    p.add_argument('out',type=Path)
    a = p.parse_args()
    data = collect(a.runs)
    groups,controls,paths = assemble(data)
    a.out.mkdir(parents=True,exist_ok=False)
    write(a.out/'length_paths.csv',paths)
    totals,bins,pairs=[],[],[]
    for (cohort,detector,budget,method),rows in sorted(groups.items()):
        key = dict(cohort=cohort,detector=detector,budget=budget,method=method)
        totals.append(dict(**key,**summary(rows)))
        for metric in ('arc','span'):
            for lo,hi in zip(BINS,BINS[1:]):
                part = [r for r in rows if lo<=r[metric]<hi]
                strict = [r for r in part if r['strict']]
                bins.append(dict(**key,metric=metric,lower_inclusive=lo,upper_exclusive=hi,n=len(part),
                                 strict=len(strict),wide=sum(r['wide'] for r in part),
                                 total=total(part,metric),strict_total=total(strict,metric)))
    for (cohort,detector,budget,method),rows in sorted(controls.items()):
        pairs.append(dict(cohort=cohort,detector=detector,budget=budget,control=method,
                          **pair_table(rows)))
    write(a.out/'length_summary.csv',totals)
    write(a.out/'length_bins.csv',bins)
    write(a.out/'length_controls.csv',pairs)


if __name__=='__main__':
    main()
