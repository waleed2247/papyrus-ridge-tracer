"""Join the pinned public OneSheet v0.20.0 table to the local PHerc. 139 results."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = '30779a65b56547018c746f91c1ad45851111c2a4a9d312e1efb71e46cd5ea017'
ORDER = ('both', 'cutter only', 'count only', 'neither')


def index(rows):
    result = {}
    for row in rows:
        key = row['case']
        if key in result:
            raise ValueError('duplicate case ' + key)
        result[key] = row
    if len(result) != 28:
        raise ValueError('expected all 28 cases')
    return result


def crosscheck(document):
    external = index(document['rows'])
    with (HERE / 'onesheet.csv').open() as f:
        local = index(csv.DictReader(f))
    with (HERE / 'fibers' / 'coverage' / 'audit.csv').open() as f:
        audit = index(csv.DictReader(f))
    if external.keys() != local.keys() or external.keys() != audit.keys():
        raise ValueError('different case sets')
    counts = Counter()
    for key, r in external.items():
        original = local[key]
        report = (r['failed'], r['cutter'], r['kept_pct'], r['wrong_pct'])
        expected = (bool(int(original['failed'])), original['decision'],
                    original['kept_pct'], float(original['wrong_pct']))
        if report != expected or type(r['failed']) is not bool:
            raise ValueError('outcome mismatch ' + key)
        if r['count'] not in ('pass', 'flag') or r['cutter'] not in ('pass', 'flag', 'refused'):
            raise ValueError('unknown decision ' + key)
        cutter = r['cutter'] != 'pass'
        count = r['count'] != 'pass'
        if cutter and count:
            tier = 'both'
        elif cutter:
            tier = 'cutter only'
        elif count:
            tier = 'count only'
        else:
            tier = 'neither'
        subsets = ['all', 'short' if original['size'] == '40' else 'longer']
        if audit[key]['unique_representative'] == '1':
            subsets.append('distinct')
        for group in subsets:
            counts[group, tier, r['failed']] += 1
    for name, tiers in [('cutter', ORDER[:2]), ('count', (ORDER[0], ORDER[2])),
                        ('either', ORDER[:3])]:
        for failed, label in [(True, 'failures'), (False, 'good')]:
            observed = sum(counts['all', tier, failed] for tier in tiers)
            if observed != document['summary'][name + ' flags of ' + label]:
                raise ValueError('summary disagrees with case rows')
    return counts


def table(path):
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != PIN:
        raise ValueError('expected the pinned OneSheet extension-check.json')
    totals = crosscheck(json.loads(payload))
    print('subset,stopped_by,failed,passed')
    for group in ('all', 'distinct', 'short', 'longer'):
        for tier in ORDER:
            print(group, tier, totals[group, tier, True], totals[group, tier, False], sep=',')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('json_path', type=Path)
    table(parser.parse_args().json_path)
