"""Combine per-cube diagnostics. Run after audit_inputs, audit_paths and audit_spacing."""
from pathlib import Path
from statistics import median, mean
from collections import Counter
import argparse
import csv

from audit_paths import INDEX, group


def read(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def summarize(cohort, ns, data, inputs, spacing):
    rows = [r for n in ns for r in data[n]]
    result = dict(cohort=cohort, cubes=len(ns))
    for key in inputs[ns[0]]:
        if key in ('cube','cohort'):
            continue
        values = [float(inputs[n][key]) for n in ns]
        result[key] = int(sum(values)) if key=='seeds' else round(mean(values),5)
    result['eligible_labels'] = sum(len({r['label'] for r in data[n]}) for n in ns)
    labels = [len({r['label'] for r in data[n] if r['why2']=='pass'}) for n in ns]
    result['strict_labels'] = sum(labels)
    result['ideal_ten'] = sum(min(10,k) for k in labels)
    result['ideal_fifty'] = sum(min(50,k) for k in labels)
    for tag in ('odd','even'):
        result[tag+'_spacing'] = round(mean(float(spacing[n][tag+'_median_edge']) for n in ns),4)
        for budget in (10,50):
            key = f'{tag}_{budget}_r2'
            result[key] = sum(int(spacing[n][key]) for n in ns)
    for budget in (0,10,50):
        chosen = [r for r in rows if not budget or 0 < int(r['ct_rank'])<=budget]
        prefix = {0:'all_',10:'ten_',50:'fifty_'}[budget]
        result[prefix+'n'] = len(chosen)
        counts = Counter(r['why2'] for r in chosen)
        for reason in ('pass','both_far','one_far','endpoint_tie','different_ids','interior_far','interior_ids'):
            result[prefix+reason] = counts[reason]
        result[prefix+'wide'] = sum(r['why4']=='pass' for r in chosen)
        result[prefix+'any_90'] = sum(float(r['near2'])>=.90 for r in chosen)
        for k in ('original2','possible_endpoints','possible_fixed','any2','identity2','agree2','halo2'):
            result[prefix+k] = sum(int(r[k]) for r in chosen)
        for k in ('span','median_dist','end_dist','near2','owner_rate','axial'):
            result[prefix+k] = round(median(float(r[k]) for r in chosen),5)
        for label, predicate in [('edge',lambda r:int(r['boundary'])<=2),
                                  ('short_interior',lambda r:50<=float(r['span'])<100 and int(r['boundary'])>2)]:
            subset = [r for r in chosen if predicate(r)]
            result[prefix+label] = len(subset)
            result[prefix+label+'_strict'] = sum(r['why2']=='pass' for r in subset)
        for direction in 'zyx':
            orient = [r for r in chosen if r['direction']==direction]
            result[prefix+direction] = len(orient)
            result[prefix+direction+'_strict'] = sum(r['why2']=='pass' for r in orient)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs',type=Path)
    p.add_argument('paths',type=Path)
    p.add_argument('spacing',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    inputs={r['cube']:r for r in read(a.inputs)}
    spacing={r['cube']:r for r in read(a.spacing)}
    data={n:read(a.paths/(n+'.csv')) for n in INDEX}
    if any(set(x)!=set(INDEX) for x in (inputs,spacing,data)):
        raise ValueError('incomplete input')
    for n in INDEX:
        if any(r['cube']!=n or r['cohort']!=group(n) for r in data[n]+[inputs[n],spacing[n]]):
            raise ValueError('cohort inconsistency')
    a.out.mkdir(exist_ok=True)
    groups=sorted({group(n) for n in INDEX})
    write(a.out/'audit_cohorts.csv',[summarize(g,[n for n in INDEX if group(n)==g],data,inputs,spacing)
                                     for g in groups])
    write(a.out/'audit_cubes.csv',[dict(cube=n,**summarize(group(n),[n],data,inputs,spacing)) for n in sorted(INDEX)])


if __name__=='__main__':
    main()
