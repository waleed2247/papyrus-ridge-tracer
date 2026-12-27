"""Select original-P triplets without using the answer field. Public inputs only."""
import csv
from pathlib import Path
import sys

import transfer as t
import catalog


def select(root):
    source = root / 'places_fibres_through_P.csv'
    hundred = root / 'hundred.csv'
    t.check(t.digest(source) == t.LIST_SHA and t.digest(hundred) == t.s.PIN, 'wrong draw')
    with source.open(encoding='utf-8-sig', newline='') as f:
        ids = [(r['scroll'],r['place']) for r in csv.DictReader(f)]
    t.check(len(ids) == len(set(ids)) == 94, 'wrong cohort')
    known = {tuple(pts[1:].flat) for _, pts in t.s.rows(hundred)}
    for scan in t.VOLUMES:
        path = root / ('PHerc' + scan + '_all_places.csv')
        t.check(t.digest(path) == catalog.PINS[scan], 'catalogue mismatch')
        entries = {}
        with path.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                item = entries.setdefault(row['place'], {})
                item[row['mark']] = tuple(int(row[c]) for c in 'zyx')
        output = root / ('PHerc' + scan + '_new.csv')
        with output.open('x', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(['place','mark','z','y','x'])
            for scroll, place in ids:
                if scroll != 'PHerc' + scan:
                    continue
                data = entries[place]
                pair = tuple((x - .5)/2 for mark in t.branch.NAMES for x in data[mark])
                if scan == '0139' and pair in known:
                    continue
                for mark in ('P', *t.branch.NAMES):
                    writer.writerow([place,mark,*data[mark]])
        print(scan, len(t.inputs(root, scan)), t.digest(output))


if __name__ == '__main__':
    select(Path(sys.argv[1]))
