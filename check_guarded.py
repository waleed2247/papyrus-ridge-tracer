"""Verify Guarded cards and optionally rerun the mask predictor and ScrollGT."""

import argparse
import collections
import csv
from decimal import Decimal
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from reproduce import inspect_output, verify
from summary import GROUPS, collect, pair, read, wins

ROOT = Path(__file__).resolve().parent
SCORES = ROOT / 'scores'
CARDS = SCORES / 'guarded'
ENTRY = ROOT / 'portable' / 'guarded.py'
REASONS = ('same_id', 'too_long', 'third_id', 'accept')


def decision_counts(path):
    counts = collections.Counter()
    with path.open(newline='') as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ['proposal_index', 'decision']:
            raise ValueError('Unexpected decision log header')
        for index, row in enumerate(rows):
            reason = row['decision']
            if row['proposal_index'] != str(index) or reason not in REASONS:
                raise ValueError('Invalid decision record')
            counts[reason] += 1
    return dict(counts)


def rerun(gt, name, info, record):
    target = gt / 'data' / ('fibers_' + name)
    for filename, sha in info['inputs'].items():
        verify(target / filename, sha)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    env.pop('PYTHONPATH', None)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        mask = folder / 'mask.npz'
        output = folder / 'prediction'
        shutil.copyfile(target / 'mask.npz', mask)
        verify(mask, record['input_sha256'])
        subprocess.run([sys.executable, '-B', str(ENTRY), str(mask), str(output)],
                       check=True, env=env, cwd=folder, stdout=sys.stderr)
        observed = inspect_output(output, mask, info['side'], 'repair')
        if any(record[key] != value for key, value in observed.items()):
            raise ValueError('Prediction mismatch on ' + name)
        decisions = output / 'decisions.csv'
        verify(decisions, record['decisions_sha256'])
        if decision_counts(decisions) != record['decisions']:
            raise ValueError('Decision counts differ on ' + name)
        env['PYTHONPATH'] = str(gt / 'src')
        card = folder / 'card.json'
        subprocess.run([sys.executable, '-P', '-B', '-m', 'scrollgt.cli',
                        'score-fibers', str(output / 'labels.npy'), str(target),
                        '--json-out', str(card)], cwd=folder, env=env,
                       check=True, stdout=subprocess.DEVNULL)
        if read(card) != read(CARDS / ('fibers_' + name + '.json')):
            raise ValueError('Full scorecard differs on ' + name)
        print('Verified prediction, decisions and scorecard for', name, file=sys.stderr)


def verify_cards(index, records):
    cubes = collect()
    expected = {'fibers_' + name + '.json' for name in cubes}
    if (set(cubes) != set(records) or set(cubes) != set(index['cubes'])
            or expected != {p.name for p in CARDS.glob('*.json')}):
        raise ValueError('Expected the complete benchmark set')
    for rel in ('portable/repair.py', 'portable/ridge/trace.py'):
        verify(ROOT / rel, index['predictors'][rel])
    for name, methods in cubes.items():
        entry = records[name]
        info = index['cubes'][name]
        verify(ENTRY, entry['predictor_sha256'])
        path = CARDS / ('fibers_' + name + '.json')
        verify(path, entry['card_sha256'])
        card = read(path)
        base = read(SCORES / 'repair' / path.name)
        variable = {'metrics', 'below_baseline'}
        below = card['metrics']['erl'] < card['floors']['floor_connected_components']['erl']
        if (card['below_baseline'] is not below
                or {k: v for k, v in card.items() if k not in variable}
                != {k: v for k, v in base.items() if k not in variable}):
            raise ValueError('Scorecard identity or floors differ for ' + name)
        if (entry['cube'] != name or entry['input_sha256'] != info['inputs']['mask.npz']
                or set(entry['decisions']) - set(REASONS)
                or any(type(n) is not int or n < 0 for n in entry['decisions'].values())
                or card['metrics']['pred_length'] != float(methods['cc']['pred_length']) + entry['added']):
            raise ValueError('Inconsistent record for ' + name)
        methods['guarded'] = {k: str(v) for k, v in card['metrics'].items()}
        methods['guarded']['added'] = str(entry['added'])
    with (SCORES / 'guarded-dev.csv').open(newline='') as stream:
        development = list(csv.DictReader(stream))
    cohort = sorted(name for name, entry in index['cubes'].items()
                    if entry['archive_stage'] == 'development')
    if [row['cube'] for row in development] != cohort or len(cohort) != 6:
        raise ValueError('Unexpected development cohort')
    for row in development:
        name = row['cube']
        methods = cubes[name]
        counts = records[name]['decisions']
        if (int(row['proposals']) != sum(counts.values())
                or any(int(row[reason]) != counts.get(reason, 0) for reason in REASONS)):
            raise ValueError('Development proposal mismatch on ' + name)
        for method in ('cc', 'repair', 'guarded'):
            for metric in ('erl', 'erl_merge_penalized', 'splits', 'merges'):
                if Decimal(row[method + '_' + metric]) != Decimal(methods[method][metric]):
                    raise ValueError('Development metric mismatch on ' + name)
            if method != 'cc':
                added = int(row[method + '_added'])
                if (added != int(methods[method]['added'])
                        or not 0 <= int(row[method + '_near']) <= added):
                    raise ValueError('Development volume mismatch on ' + name)
    return cubes


def table(cubes):
    yield '| Cohort | n | Components | Ridge v2.1 | Repair | Guarded | Both ↑ vs CC |'
    yield '|---|---:|---:|---:|---:|---:|---:|'
    groups = []
    for side, split, scroll, expected in GROUPS:
        rows = [methods for name, methods in cubes.items()
                if name.startswith(scroll.lower() + '_') and int(methods['cc']['side']) == side
                and methods['cc']['split'] == split]
        if len(rows) != expected:
            raise ValueError('Unexpected cohort size')
        label = f'{scroll} {side}³ {split.replace("_", " ")}'
        groups.append((label, rows))
        pairs = [pair([r[method] for r in rows]) for method in ('cc', 'ridge', 'repair', 'guarded')]
        yield '| ' + ' | '.join([label, str(len(rows)), *pairs, str(wins(rows, 'guarded', 'cc'))]) + ' |'
    yield ''
    yield '| Cohort | Inferred voxels | Merge events | Splits | Precision | Coverage |'
    yield '|---|---:|---:|---:|---:|---:|'

    def values(rows, method, metric, digits):
        total = sum(Decimal(str(r[method][metric])) for r in rows)
        if metric == 'added':
            return f'{int(total):,}'
        return f'{total / len(rows):.{digits}f}'

    for label, rows in groups:
        columns = [label]
        for metric, digits in [('added', 0), ('merges', 2), ('splits', 2), ('precision', 4), ('coverage', 4)]:
            columns.append(' → '.join(values(rows, m, metric, digits) for m in ('repair', 'guarded')))
        yield '| ' + ' | '.join(columns) + ' |'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gt', type=Path, help='local ScrollGT checkout with data')
    parser.add_argument('cubes', nargs='*', help='bare cube IDs, all 21 if omitted with --gt')
    args = parser.parse_args()
    index = read(ROOT / 'manifest.json')
    records = read(SCORES / 'guarded.json')
    cubes = verify_cards(index, records)
    if args.gt:
        gt = args.gt.resolve()
        names = args.cubes or sorted(cubes)
        if len(set(names)) != len(names) or set(names) - set(cubes):
            parser.error('Use unique known cube IDs')
        for rel, sha in index['scorer'].items():
            verify(gt / rel, sha)
        for name in names:
            rerun(gt, name, index['cubes'][name], records[name])
    elif args.cubes:
        parser.error('Pass --gt to rerun cubes')
    print('\n'.join(table(cubes)))


if __name__ == '__main__':
    main()
