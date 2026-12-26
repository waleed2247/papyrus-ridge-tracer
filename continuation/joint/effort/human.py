"""Validate one reader's responses and replay the frozen PHerc. 332 alternatives."""
import argparse
import csv
import math
from pathlib import Path
from policy import HERE, MODES, load, write, meshes, action
from guide import choose
from reader import validate_mark
from compare import inventory, curve

COLUMNS = ['patch','status','x','y','z','elapsed_seconds']


def parse(paths,expected):
    answers = {}
    for src in paths:
        with src.open(encoding='utf-8-sig',newline='') as f:
            rows = csv.DictReader(f,strict=True)
            if rows.fieldnames != COLUMNS:
                raise ValueError('wrong reader CSV header')
            for r in rows:
                if None in r or None in r.values():
                    raise ValueError('missing or extra fields')
                name = r['patch']
                if name not in expected or name in answers:
                    raise ValueError('unexpected or repeated patch')
                sec = float(r['elapsed_seconds'])
                if not math.isfinite(sec) or sec < 0:
                    raise ValueError('invalid elapsed time')
                xyz = [r[k] for k in 'xyz']
                if r['status']=='marked':
                    point = tuple(map(float,xyz))
                    if not all(map(math.isfinite,point)):
                        raise ValueError('invalid mark')
                elif r['status']=='ambiguous' and not any(xyz):
                    point = None
                else:
                    raise ValueError('invalid response')
                answers[name] = (sec,point)
    if not answers or not math.isfinite(sum(x[0] for x in answers.values())):
        raise ValueError('empty or invalid session')
    return answers


def decisions(work,pred,paths):
    pins = load(HERE/'fits43.csv')
    q = load(HERE/'queue43.csv')
    ordered = sorted(q,key=lambda r:int(r['priority_rank']))
    by_name = {r['patch']:r for r in pins}
    if (len(pins)!=43 or len(by_name)!=43 or {r['patch'] for r in q}!=set(by_name)
            or [int(r['priority_rank']) for r in ordered]!=list(range(1,44))):
        raise ValueError('changed inventory')
    answers = parse(paths,by_name)
    results = {}
    for r in ordered:
        key = r['patch']
        if key not in answers:
            continue
        sec,pt = answers[key]
        geom = meshes(pred,by_name[key])
        if pt is None:
            dist = {}
            selected = conservative = 'wide'
        else:
            validate_mark(work,pred,key,pt)
            selected,dist = choose(geom,pt)
            conservative = action(dist)
        results[key] = dict(patch=key,priority_rank=r['priority_rank'],
                            status='ambiguous' if pt is None else 'marked',
                            elapsed_seconds=sec,nearest=selected,margin=conservative,
                            **{m+'_distance':dist.get(m,'') for m in MODES})
    return ordered,by_name,results


def export(directory,pred,ordered,pins,results,budget):
    from grow import write_mesh
    if not all(r['patch'] in results for r in ordered[:budget]):
        raise ValueError('missing answers inside requested budget')
    directory.mkdir()
    manifest = []
    for i,r in enumerate(ordered):
        key = r['patch']
        mode = results[key]['nearest'] if i<budget else 'wide'
        xyz = meshes(pred,pins[key])[mode]
        check = write_mesh(directory/(key+'.tifxyz'),xyz)
        if check!=pins[key][mode]:
            raise ValueError('mesh export mismatch')
        manifest.append(dict(patch=key,requested=int(i<budget),mode=mode,sha256=check))
    write(directory/'export.csv',manifest)


def report(results):
    records = inventory(43)
    if set(results) != {r['patch'] for r in records}:
        raise ValueError('complete cohort required')
    for r in records:
        item = results[r['patch']]
        r.update(status=item['status'],elapsed_seconds=item['elapsed_seconds'])
    rows = []
    for rule in ('nearest','margin'):
        modes = [results[r['patch']][rule] for r in records]
        for row in curve(records,modes):
            rows.append(dict(rule=rule,**row))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('pred',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('responses',type=Path,nargs='+',help='one reader, disjoint rows')
    p.add_argument('--export',type=int,choices=(21,43),
                   help='export all 43 TIFXYZ fits with this budget, nearest selector')
    a = p.parse_args()
    ordered,pins,results = decisions(a.work,a.pred,a.responses)
    if a.export and not all(r['patch'] in results for r in ordered[:a.export]):
        p.error('missing answers inside requested budget')
    a.dest.mkdir()
    write(a.dest/'decisions.csv',list(results.values()))
    ambiguous = sum(r['status']=='ambiguous' for r in results.values())
    print(len(results),'of 43 responses,',ambiguous,'ambiguous')
    if a.export:
        export(a.dest/'meshes',a.pred,ordered,pins,results,a.export)
    if len(results)==43:
        rows = report(results)
        write(a.dest/'curves.csv',rows)
        write(a.dest/'summary.csv',[r for r in rows if
              (r['order']=='priority' and r['requests'] in (0,43)) or r['requests']==21])
    else:
        print('Partial session. No cohort score or effort estimate.')


if __name__=='__main__':
    main()
