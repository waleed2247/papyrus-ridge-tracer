"""Offline operator pilot. The coordinator keeps the key separate from review packets."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import secrets
import shutil
import time

ARMS = ('growpatch', 'selective', 'blend')
SURFACES = ('A', 'C', 'D')
READERS = ('R1', 'R2', 'R3')
KEY = 'reader period surface arm code input_sha256 total_mm2'
QUEUE = 'code input_sha256'
RECORD = 'code input_sha256 elapsed_ns outcome final_sha256'
JUDGMENT = 'code surface final_sha256 independent_ct connected_mm2'
FILES = ('x.tif', 'y.tif', 'z.tif', 'meta.json')


def require(condition, why):
    if not condition:
        raise ValueError(why)


def read(path, fields, size):
    with path.open(newline='', encoding='utf-8-sig') as f:
        table = csv.DictReader(f)
        require(table.fieldnames == fields.split(), f'bad columns in {path}')
        rows = list(table)
    require(len(rows) == size and all(None not in r and all(r.values()) for r in rows),
            f'incomplete or extra rows in {path}')
    return rows


def write(path, fields, rows):
    with path.open('x', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fields.split(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def mesh(path, dest=None):
    """Bind the four files to a result. A reviewer still needs to validate the mesh."""
    h = hashlib.sha256()
    if dest is not None:
        dest.mkdir(parents=True)
    for name in FILES:
        data = (path/name).read_bytes()
        if name == 'meta.json':
            require(isinstance(json.loads(data), dict), 'missing mesh metadata')
        else:
            require(len(data) > 8 and data[:4] in
                    (b'II*\0', b'MM\0*', b'II+\0', b'MM\0+'), 'expected TIFF')
        h.update(hashlib.sha256(data).digest())
        if dest is not None:
            (dest/name).write_bytes(data)
    return h.hexdigest()


def queue(rows):
    return [dict(code=r['code'], input_sha256=r['input_sha256']) for r in rows]


def validate_codes(rows):
    codes = {r['code'] for r in rows}
    require(len(codes) == len(rows) and all(len(x) == 16 and
            all(c in '0123456789abcdef' for c in x) for x in codes), 'invalid task codes')


def validate_key(rows):
    validate_codes(rows)
    factors = {'reader': READERS, 'period': '123', 'surface': SURFACES, 'arm': ARMS}
    for a, b in itertools.combinations(factors, 2):
        require({(r[a], r[b]) for r in rows} == set(itertools.product(factors[a], factors[b])),
                'unbalanced schedule')
    for surface in SURFACES:
        caps = {float(r['total_mm2']) for r in rows if r['surface'] == surface}
        require(len(caps) == 1 and 0 < caps.pop() < math.inf, 'bad growth area')


def prepare(trial, study):
    limits = {r['surface']: r['total_mm2'] for r in read(trial/'areas.csv', 'surface total_mm2', 3)}
    require(set(limits) == set(SURFACES), 'expected A, C and D')
    study.mkdir()
    rng = secrets.SystemRandom()
    surfaces, arms = rng.sample(SURFACES, 3), rng.sample(ARMS, 3)
    rows = []
    for i, reader in enumerate(READERS):
        for j in range(3):
            surface, arm = surfaces[(i+j) % 3], arms[(2*i+j) % 3]
            code = secrets.token_hex(8)
            digest = mesh(trial/surface/arm, study/reader/'inputs'/code)
            rows.append(dict(reader=reader, period=str(j+1), surface=surface, arm=arm,
                             code=code, input_sha256=digest, total_mm2=limits[surface]))
        write(study/reader/'queue.csv', QUEUE, queue(rows[-3:]))
    validate_key(rows)
    write(study/'key.csv', KEY, rows)


def run(packet):
    rows = read(packet/'queue.csv', QUEUE, 3)
    validate_codes(rows)
    final = packet/'final'
    final.mkdir()  # No timing retries or partial session pooling.
    for period, item in enumerate(rows, 1):
        code = item['code']
        input(f'Task {period}/3. Press Enter to start the clock and reveal the mesh. ')
        start = time.perf_counter_ns()
        require(mesh(packet/'inputs'/code, final/code) == item['input_sha256'], 'input changed')
        print('Inspect in CT and save the final mesh here:', (final/code).resolve())
        answer = ''
        while answer not in ('done', 'uncertain'):
            answer = input('After saving, type done or uncertain: ').strip()
        elapsed = time.perf_counter_ns() - start
        row = dict(**item, elapsed_ns=elapsed, outcome=answer, final_sha256=mesh(final/code))
        write(final/(code+'.csv'), RECORD, [row])


def collect(study):
    key = read(study/'key.csv', KEY, 9)
    validate_key(key)
    for reader in READERS:
        ordered = sorted((r for r in key if r['reader'] == reader), key=lambda r:r['period'])
        require(queue(ordered) == read(study/reader/'queue.csv', QUEUE, 3), 'wrong packet')
    for task in key:
        folder = study/task['reader']
        code = task['code']
        row, = read(folder/'final'/(code+'.csv'), RECORD, 1)
        require(queue([task]) == queue([row]) and row['outcome'] in ('done', 'uncertain')
                and row['elapsed_ns'].isascii() and row['elapsed_ns'].isdigit()
                and int(row['elapsed_ns']) > 0, 'invalid response')
        require(mesh(folder/'inputs'/code) == row['input_sha256']
                and mesh(folder/'final'/code) == row['final_sha256'], 'changed mesh')
        task.update(row)
    return sorted(key, key=lambda r:r['code'])


def handoff(study, blind):
    tasks = collect(study)
    blind.mkdir()
    table = []
    for t in tasks:
        code = t['code']
        require(mesh(study/t['reader']/'final'/code, blind/code) == t['final_sha256'], 'changed final')
        table.append({k:t[k] for k in ('code', 'surface', 'final_sha256')})
    write(blind/'areas.csv', JUDGMENT, table)


def report(study, blind):
    tasks = collect(study)
    judgments = read(blind/'areas.csv', JUDGMENT, 9)
    validate_codes(judgments)
    by_code = {r['code']:r for r in judgments}
    require(set(by_code) == {r['code'] for r in tasks}, 'wrong decisions')
    totals = []
    for arm in ARMS:
        area, ns, uncertain = 0., 0, 0
        for t in tasks:
            if t['arm'] != arm:
                continue
            v = by_code[t['code']]
            require(v['surface'] == t['surface'] and v['final_sha256'] == t['final_sha256']
                    == mesh(blind/t['code']), 'decision does not match the final mesh')
            require(v['independent_ct'] in ('verified', 'unresolved'), 'independent CT check required')
            value = float(v['connected_mm2'])
            require(0 <= value <= float(t['total_mm2']), 'area outside the growth strip')
            if v['independent_ct'] == 'unresolved':
                require(value == 0, 'unresolved area cannot earn credit')
            if t['outcome'] == 'uncertain' or v['independent_ct'] == 'unresolved':
                uncertain += 1
            else:
                area += value
            ns += int(t['elapsed_ns'])
        totals.append(dict(arm=arm, tasks=3, uncertain=uncertain, connected_mm2=area,
                           seconds=ns/1e9, mm2_per_hour=area*3.6e12/ns))
    return totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(required=True)
    for function, paths in [(prepare, 'trial study'), (run, 'packet'),
                            (handoff, 'study blind'), (report, 'study blind')]:
        command = actions.add_parser(function.__name__)
        for path in paths.split():
            command.add_argument(path, type=Path)
        command.set_defaults(action=function)
    args = vars(parser.parse_args())
    result = args.pop('action')(**args)
    if result is not None:
        print(json.dumps(result, indent=2, allow_nan=False))
