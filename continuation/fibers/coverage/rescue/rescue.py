"""Post hoc PHerc. 139 referral audit. A referral is a request for review."""
import argparse
import csv
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve()
COVERAGE = HERE.parents[1]
sys.path[:0] = [str(HERE.parents[3]), str(COVERAGE)]
import check_windings


@dataclass(frozen=True)
class Inputs:
    """No reference labels, naming information or benchmark scores."""
    size: int
    complete: bool
    cutter: str
    winding: str
    agree: float
    local: int
    seed: int

    def __post_init__(self):
        if (self.cutter not in ('flag', 'refused', 'pass') or self.winding not in ('flag', 'pass')
                or not 0 <= self.agree <= 1 or not 0 <= self.seed <= self.local <= self.size**2):
            raise ValueError('invalid screening input')

    @property
    def strong(self):
        return self.local > 0 and 3 * self.seed >= self.local

    @property
    def eligible(self):
        return (self.complete and self.agree > 0 and self.cutter != 'refused'
                and ((self.cutter == 'flag') != (self.winding == 'flag')))


def decisions(x):
    """True means still referred. Use integer counts at the one-third boundary."""
    cutter = x.cutter != 'pass'
    count = x.winding != 'pass'
    either = cutter or count
    fiber_stop = not x.complete or x.agree == 0 or not x.strong
    return dict(
        cutter=cutter,
        winding=count,
        either=either,
        drop_all_eligible=either and not x.eligible,
        drop_short_eligible=either and not (x.eligible and x.size == 40),
        drop_supported=either and not (x.eligible and x.strong),
        drop_supported_cutter_only=either and not (x.eligible and x.strong and cutter),
        winding_downgrade=count and fiber_stop,
        winding_or_weak=count or fiber_stop,
    )


def read_table(name):
    with (COVERAGE / name).open() as f:
        return check_windings.index(csv.DictReader(f))


def load_cases(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != check_windings.PIN:
        raise ValueError('expected pinned OneSheet v0.20.0 extension-check.json')
    doc = json.loads(raw)
    check_windings.crosscheck(doc)
    public = check_windings.index(doc['rows'])
    audit = read_table('audit.csv')
    coverage = read_table('coverage.csv')
    wrong = read_table('wrong_cells.csv')
    if not public.keys() == coverage.keys() == wrong.keys() == audit.keys():
        raise ValueError('inconsistent case sets')
    cases = []
    kept = set()
    for key in sorted(public):
        j, c, a, b = public[key], coverage[key], audit[key], wrong[key]
        n = int(c['size'])
        total = n*n
        errors = int(b['wrong_or_uncovered'])
        if (any(a[k] != v for k, v in c.items()) or total != int(c['requested'])
                or total != int(b['cells']) or n != int(b['size']) or errors != int(a['wrong'])
                or j['failed'] != bool(int(a['failure'])) or j['cutter'] != a['decision']
                or float(b['wrong_pct']) != j['wrong_pct'] or j['failed'] != (j['wrong_pct'] > 10)
                or not 0 <= int(c['usable']) <= int(c['valid']) <= total):
            raise ValueError('inconsistent fields for ' + key)
        x = Inputs(n, int(c['usable']) == total, j['cutter'], j['count'], j['agree'],
                   int(c['local6']), int(c['seed6']))
        unique = int(a['unique_representative'])
        if unique:
            if unique != 1 or c['geometry_sha256'] in kept:
                raise ValueError('invalid distinct subset')
            kept.add(c['geometry_sha256'])
        cases.append((key, x, unique, j['failed'], j['wrong_pct']))
    if len(kept) != 24 or kept != {r['geometry_sha256'] for r in coverage.values()}:
        raise ValueError('incomplete distinct subset')
    return cases, coverage


def scores(truth, referred):
    if len(truth) != len(referred) or not truth:
        raise ValueError('outcome length mismatch')
    tp = sum(a and b for a, b in zip(truth, referred))
    fp = sum(not a and b for a, b in zip(truth, referred))
    return dict(n=len(truth), failures=sum(truth), referred=tp+fp, retained_failures=tp,
                false_alarms=fp, missed_failures=sum(truth)-tp)


def summaries(cases):
    groups = dict(all=cases, distinct=[r for r in cases if r[2]],
                  short=[r for r in cases if r[1].size == 40],
                  longer=[r for r in cases if r[1].size > 40])
    for group, rows in groups.items():
        flags = [decisions(row[1]) for row in rows]
        for method in flags[0]:
            yield dict(group=group, method=method,
                       **scores([r[3] for r in rows], [f[method] for f in flags]))


def details(cases):
    for key, x, unique, bad, wrong in cases:
        yield dict(case=key, size=x.size, unique_representative=unique,
                   cutter_result=x.cutter, winding_result=x.winding, agreement=x.agree,
                   complete=int(x.complete), eligible=int(x.eligible), local6=x.local, seed6=x.seed,
                   seed_share_pct=round(100*x.seed/x.local, 5) if x.local else '',
                   **{k: int(v) for k, v in decisions(x).items()},
                   wrong_pct=wrong, failed=int(bad))


def sensitivity(cases, coverage, maps):
    """Change only the support readout, not the underlying trace extraction."""
    import cards
    tests = [('radius_' + str(i), i, slice(None)) for i in range(1, 10)]
    tests.extend([
        ('first_8_only', 6, slice(8)), ('first_40_only', 6, slice(40)),
        ('drop_first_1', 6, slice(1, None)), ('drop_first_8', 6, slice(8, None)),
        ('last_8_only', 6, slice(-8, None)),
    ])
    results = {name: [] for name, _, _ in tests}
    for key, x, *_ in cases:
        path = maps / (key + '.npz')
        if {k: str(v) for k, v in cards.card(path).items()} != coverage[key]:
            raise ValueError('map does not match coverage card ' + key)
        _, _, local2, seed2, _, _ = cards.load(path)
        for name, radius, sl in tests:
            y = replace(x, local=int((local2[:, sl] <= radius**2).sum()),
                        seed=int((seed2[:, sl] <= radius**2).sum()))
            results[name].append(decisions(y)['drop_supported'])
    truth = [row[3] for row in cases]
    for name, flags in results.items():
        yield dict(test=name, method='drop_supported', **scores(truth, flags),
                   missed_ids='|'.join(row[0] for row, flag in zip(cases, flags) if row[3] and not flag))
    # This is an outcome perturbation only. It never changes the screen.
    alt = [row[4] > 9.5 for row in cases]
    for method in ('either', 'drop_short_eligible', 'drop_supported', 'drop_supported_cutter_only'):
        flags = [decisions(row[1])[method] for row in cases]
        yield dict(test='wrong_above_9.5_pct', method=method, **scores(alt, flags),
                   missed_ids='|'.join(row[0] for row, flag, bad in zip(cases, flags, alt) if bad and not flag))


def run(path, out, maps=None):
    cases, coverage = load_cases(path)
    tables = {'cases.csv': list(details(cases)), 'summary.csv': list(summaries(cases))}
    if maps is not None:
        tables['sensitivity.csv'] = list(sensitivity(cases, coverage, maps))
    out.mkdir(parents=True, exist_ok=False)
    for filename, rows in tables.items():
        with (out / filename).open('x', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('one_sheet_json', type=Path)
    parser.add_argument('out', type=Path, help='new output directory')
    parser.add_argument('--maps', type=Path, help='optional directory of 28 NPZ maps')
    args = parser.parse_args()
    run(args.one_sheet_json, args.out, args.maps)
