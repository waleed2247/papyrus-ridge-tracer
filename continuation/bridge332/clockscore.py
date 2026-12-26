"""Score a complete ridge-clock-1 packet locally. Keep the answer key private.

python clockscore.py key.json result.json fresh_directory
"""
import argparse
import csv
import json
import math
from pathlib import Path
import re

import numpy as np
from scipy.spatial import cKDTree

import bench

PROTOCOL = 'ridge-clock-1'
METHODS = ('straight', 'guided')
LIMIT_MS = 90000
TOL_UM = 38
WINDOW_MM = 2.399
SPAN_MM = WINDOW_MM / 4


def require(ok, why):
    if not ok:
        raise ValueError(why)


def integer(x, lower, upper):
    return type(x) is int and lower <= x <= upper


def finite(x):
    return type(x) in (int, float) and -1e10 < x < 1e10 and math.isfinite(x)


def load(path):
    def unique(items):
        obj = dict(items)
        require(len(items) == len(obj), 'duplicate JSON key')
        return obj

    def invalid(x):
        raise ValueError(f'invalid JSON value {x}')

    return json.loads(path.read_text(encoding='utf-8-sig'),
                      object_pairs_hook=unique, parse_constant=invalid)


def point(t, y):
    require(finite(t) and 0 < t < 1 and finite(y) and -44 <= y <= 44,
            'bad image point')
    return [t, y]


def replay(record):
    """Replay edits independently and cross-check the exported final state."""
    status = record.get('status')
    ms, hidden = record.get('ms'), record.get('hidden_ms')
    require(status in ('done', 'skip', 'timeout'), 'invalid status')
    require(integer(ms, 1, LIMIT_MS) and integer(hidden, 0, ms), 'invalid duration')
    require((status == 'timeout') == (ms == LIMIT_MS), 'inconsistent timeout')
    events = record.get('events')
    require(isinstance(events, list), 'missing events')
    state = [[], [], [], []]
    history = []
    counts = dict(add=0, clear=0, undo=0)
    prior = 0
    start = None
    hidden_total = periods = 0
    for event in events:
        require(isinstance(event, dict), 'bad event')
        op, t = event.get('op'), event.get('ms')
        require(integer(t, prior, ms), 'event clock out of sequence')
        prior = t
        if op == 'hide':
            require(start is None, 'repeated hide')
            start = t
            periods += 1
        elif op == 'show':
            require(start is not None, 'show without hide')
            hidden_total += t - start
            start = None
        else:
            require(start is None, 'edit in hidden interval')
            require(op in ('add', 'clear', 'undo'), 'unknown operation')
            counts[op] += 1
            if op == 'undo':
                require(history, 'undo with empty history')
                j, state_before = history.pop()
                state[j] = state_before
            else:
                j = event.get('span')
                require(integer(j, 0, 3), 'invalid span')
                history.append((j, state[j]))
                if op == 'clear':
                    require(state[j], 'clear of untouched span')
                    state[j] = []
                else:
                    p = point(event.get('t'), event.get('y'))
                    require(all(q[0] != p[0] for q in state[j]), 'duplicate t')
                    state[j] = sorted(state[j] + [p])
    if start is not None:
        require(status == 'timeout', 'unfinished hidden interval')
        hidden_total += ms - start
    require(abs(hidden_total - hidden) <= periods, 'hidden duration disagrees with log')
    final = record.get('final')
    require(isinstance(final, list) and len(final) == 4, 'expected four final spans')
    for points in final:
        require(isinstance(points, list), 'malformed final span')
        for p in points:
            require(isinstance(p, list) and len(p) == 2, 'malformed final point')
            point(*p)
    require(state == final, 'final geometry disagrees with event history')
    return state, counts


def xyz(raw):
    require(isinstance(raw, list) and len(raw) >= 2 and
            all(isinstance(p, list) and len(p) == 3 and all(finite(c) for c in p) for p in raw),
            'invalid XYZ path')
    p = np.array(raw, dtype=float)
    require(np.all(p >= 0) and np.all(p < [15761, 15761, 33592]), 'outside scan')
    return p


def geometry(case, state):
    """Reconstruct the displayed paths including endpoints, in native XYZ."""
    ref = xyz(case.get('ref'))
    spans = case.get('spans')
    require(isinstance(spans, list) and len(spans) == 4, 'expected four spans')
    start = 0
    for sp, points in zip(spans, state):
        require(isinstance(sp, dict), 'bad span')
        pair = xyz(sp.get('pair'))
        initial = xyz(sp.get('initial'))
        require(len(pair) == 2 and np.array_equal(ref[start], pair[0]),
                'misaligned reference start')
        require(np.allclose(initial[[0, -1]], pair, atol=.002, rtol=0),
                'initial curve has different endpoints')
        ends = np.flatnonzero(np.all(ref[start + 1:] == pair[1], axis=1))
        require(len(ends) > 0, 'missing reference endpoint')
        stop = start + 1 + int(ends[0])
        p, q = pair
        u = q - p
        v = np.array([-u[1], u[0], 0.])
        length = np.linalg.norm(v)
        require(length > 0, 'degenerate viewing plane')
        if points:
            v /= length
            path = np.vstack([p, *[p + t*u + 4*y*v for t, y in points], q])
        else:
            path = initial
        yield ref[start:stop + 1], path
        start = stop
    require(start == len(ref) - 1, 'uncovered reference tail')


def finer_max(ref, path):
    """Secondary whole-path sensitivity check at 0.1 native voxel spacing."""
    def dense(p):
        arc = bench.arc(p)
        return bench.at(p, arc, np.linspace(0, arc[-1], int(np.ceil(arc[-1]*10))+1))
    a, b = dense(ref), dense(path)
    return float(max(cKDTree(a).query(b)[0].max(), cKDTree(b).query(a)[0].max()) * bench.UM)


def score_one(case, record):
    state, counts = replay(record)
    spans = list(geometry(case, state))
    done = record['status'] == 'done'
    row = {k: case[k] for k in ('id', 'practice', 'method', 'line', 'side')}
    row.update(status=record['status'], ms=record['ms'], hidden_ms=record['hidden_ms'],
               visible_ms=record['ms']-record['hidden_ms'], **counts,
               final_points=sum(map(len, state)), window_pass=0, spans_pass=0,
               max_um='', mean_um='', fine_max_um='', fine_pass=0)
    for i in range(4):
        row[f'span{i+1}_max_um'] = ''
    path = None
    if done:
        path = np.vstack([spans[0][1], *[p[1:] for _, p in spans[1:]]])
        ref = np.asarray(case['ref'], dtype=float)
        mx, avg = bench.error(ref, path)
        fine = finer_max(ref, path)
        row.update(window_pass=int(mx <= TOL_UM), max_um=float(mx), mean_um=float(avg),
                   fine_max_um=fine, fine_pass=int(fine <= TOL_UM))
        for i, (r, p) in enumerate(spans, 1):
            d = float(bench.error(r, p)[0])
            row[f'span{i}_max_um'] = d
            row['spans_pass'] += int(d <= TOL_UM)
    return row, path


def aggregate(rows):
    """All assigned time counts, including skips, timeouts and hidden time."""
    def total(k):
        return sum(r[k] for r in rows)
    windows = total('window_pass')
    spans = total('spans_pass')
    ms = total('ms')
    return dict(assigned=len(rows), done=sum(r['status']=='done' for r in rows),
                skip=sum(r['status']=='skip' for r in rows),
                timeout=sum(r['status']=='timeout' for r in rows),
                elapsed_ms=ms, visible_ms=total('visible_ms'), hidden_ms=total('hidden_ms'),
                adds=total('add'), clears=total('clear'), undos=total('undo'),
                final_points=total('final_points'), windows_passed=windows,
                windows_passed_fine=total('fine_pass'), spans_passed=spans,
                window_mm=windows*WINDOW_MM, span_mm=spans*SPAN_MM,
                window_mm_h=windows*WINDOW_MM*3600000/ms,
                span_mm_h=spans*SPAN_MM*3600000/ms)


def score(key, result):
    require(isinstance(key, dict) and isinstance(result, dict), 'expected JSON objects')
    require(key.get('protocol') == result.get('protocol') == PROTOCOL, 'wrong protocol')
    packet = key.get('packet')
    require(isinstance(packet, str) and re.fullmatch('[a-fA-F0-9]+', packet)
            and packet == result.get('packet'), 'wrong packet')
    cases, records = key.get('cases'), result.get('records')
    require(isinstance(cases, list) and isinstance(records, list)
            and len(cases) == len(records) == 26, 'expected 26 completed records')
    rows, paths = [], {}
    for i, (case, record) in enumerate(zip(cases, records), 1):
        site = f'{i:02}'
        require(isinstance(case, dict) and isinstance(record, dict)
                and case.get('id') == record.get('id') == site, 'missing or out-of-order ID')
        require(case.get('practice') is (i <= 2) and case.get('method') in METHODS
                and isinstance(case.get('line'), str) and re.fullmatch('L[0-9]{2}', case['line'])
                and case.get('side') in ('H','I'), 'bad assignment')
        try:
            row, path = score_one(case, record)
        except ValueError as exc:
            raise ValueError(f'case {site} {exc}') from exc
        rows.append(row)
        if path is not None:
            paths[site] = path
    counted = rows[2:]
    lines = {r['line'] for r in counted}
    practice = {r['line'] for r in rows[:2]}
    require(len(lines) == 12 and len(practice) == 2 and not lines & practice,
            'expected 12 source lines distinct from practice')
    for line in lines:
        pair = [r for r in counted if r['line'] == line]
        require(len(pair) == 2 and {r['method'] for r in pair} == set(METHODS) and
                {r['side'] for r in pair} == {'H','I'}, 'unpaired line')
    arms = {m: aggregate([r for r in counted if r['method'] == m]) for m in METHODS}
    diffs = {}
    for field in ('window_mm_h', 'span_mm_h'):
        a, b = [arms[m][field] for m in METHODS]
        diffs[field+'_difference'] = b-a
        diffs[field+'_percent_change'] = (b/a-1)*100 if a else None
    control, guided = arms['straight'], arms['guided']
    if not control['windows_passed']:
        decision = 'undefined_zero_control'
    elif (10*guided['windows_passed']*control['elapsed_ms'] >=
          11*control['windows_passed']*guided['elapsed_ms'] and
          guided['windows_passed'] >= control['windows_passed']):
        decision = 'met'
    else:
        decision = 'missed'
    summary = dict(protocol=PROTOCOL, packet=packet, practice_excluded=2,
                   primary_decision=decision,
                   scored=len(counted), source_lines=len(lines), tolerance_um=TOL_UM,
                   primary='window_mm_h', secondary='span_mm_h',
                   denominator='Assigned elapsed milliseconds including skips, timeouts and hidden time',
                   arms=arms, guided_minus_straight=diffs)
    return summary, rows, paths


def run(key, result, directory):
    summary, rows, paths = score(load(key), load(result))
    directory.mkdir(parents=True, exist_ok=False)
    (directory/'traces').mkdir()
    for site, path in paths.items():
        np.savetxt(directory/'traces'/f'{site}.csv', path, delimiter=',',
                   header='x,y,z', comments='', fmt='%.17g')
    with (directory/'cases.csv').open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    report = json.dumps(summary, indent=2, allow_nan=False)
    (directory/'summary.json').write_text(report+'\n')
    print(report)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ('key', 'result', 'directory'):
        cli.add_argument(k, type=Path)
    run(**vars(cli.parse_args()))
