"""Compare locked calls with Abd Elilah's public fibre key, after fitting."""
import csv
import json
from pathlib import Path
import sys

from transfer import LIST_SHA, VOLUMES, branch, check, digest, inputs, extent


def receipt(out):
    names = ['predictions.json'] + [scan + '/pins.json' for scan in VOLUMES]
    return {name:digest(out/name) for name in names}


def count(records, which):
    called = [r for r in records if r[which] != 'none']
    yes = sum(r[which] == r['key'] for r in called)
    base = lambda rows: {name:sum(r['key'] == name for r in rows) for name in branch.NAMES}
    counts = base(called)
    return dict(total=len(records), answered=len(called), correct=yes, wrong=len(called)-yes,
                open=len(records)-len(called), always_on_all=base(records),
                always_on_called=counts, beats_both=yes>max(counts.values()),
                chosen={name:sum(r[which] == name for r in called) for name in branch.NAMES})


def tally(rows):
    result = {}
    for scan in (*VOLUMES, 'both'):
        rr = [r for r in rows if scan == 'both' or r['scan'] == scan]
        result[scan] = {field:count(rr,field) for field in ('fixed','longer')}
    a,b = result['both']['fixed'],result['both']['longer']
    result['primary'] = all(result[scan]['fixed']['beats_both'] for scan in VOLUMES)
    result['secondary'] = b['correct']-a['correct'] > b['wrong']-a['wrong']
    return result


def score(root, out):
    lock = json.loads(Path(__file__).with_name('transfer_lock.json').read_text())
    check(receipt(out) == lock, 'prediction or CT manifest differs from lock')
    groups = {k:inputs(root,k) for k in VOLUMES}
    data = json.loads((out/'predictions.json').read_text())
    ids = [(s,k) for s in VOLUMES for k in groups[s]]
    check([(r['scan'],r['place']) for r in data] == ids, 'unexpected place ordering')
    path = root/'places_fibres_through_P.csv'
    check(digest(path) == LIST_SHA, 'wrong key')
    with path.open(encoding='utf-8-sig',newline='') as f:
        truth = {(r['scroll'],r['place']):r['fibre_runs_from_P_to'] for r in csv.DictReader(f)}
    rows,unique,seen = [],[],set()
    for item in sorted(data,key=lambda r:(r['scan'],int(r['place']))):
        scan,k = item['scan'],item['place']
        pts = groups[scan][k]
        length = extent(pts)
        key = truth['PHerc'+scan,k]
        check(key in branch.NAMES and length == item['length'], 'unexpected key or view')
        call = item['vote'] if length and item['strong'] else 'none'
        check(call == item['call'], 'call differs from fit')
        row = dict(scan=scan,place=k,last_x=length,fixed=call if length==300 else 'none',
                   longer=call,key=key)
        rows.append(row)
        pair = scan,tuple(pts[1:].flat)
        if pair not in seen:
            unique.append(row)
            seen.add(pair)
    with (out/'per_place.csv').open('w',newline='') as f:
        table = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    with (out/'calls.csv').open('w',newline='') as f:
        table = csv.writer(f,lineterminator='\n')
        table.writerow(['scroll','place','view','fixed','longer','supporting_paths','evidence'])
        for row,item in zip(rows,sorted(data,key=lambda r:(r['scan'],int(r['place'])))):
            mode = {0:'invalid',300:'standard'}.get(row['last_x'],'extended')
            table.writerow(['PHerc'+row['scan'],row['place'],mode,row['fixed'],
                            row['longer'],item.get('votes',''),item.get('evidence','')])
    return dict(by_row=tally(rows), by_distinct_pair=tally(unique))


if __name__ == '__main__':
    print(json.dumps(score(*map(Path,sys.argv[1:])),indent=2))
