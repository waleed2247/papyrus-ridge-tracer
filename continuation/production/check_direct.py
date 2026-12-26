"""Check registered GrowPatch, snap and smooth with a global triangle search.

Use the benchmark's 100-voxel box, 3-voxel lateral tolerance, and winding
spacing. Compare every target with the upstream score maps. The global search
reports differences without substituting its results for official scores.
"""
from argparse import ArgumentParser
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from continuous import CASES
from crop_check import areas, global_errors, norm
from edge import approved


TRIALS = dict(zip('ABCDE', [CASES[i] for i in (0, 2, 1, 3, 4)], strict=True))
METHODS = ('growpatch', 'snap', 'smooth')


def paths(work, trial):
    if trial == 'A':
        return 'scored-', [work/'gp1', work/'post', work/'smooth']
    if trial == 'B':
        return 'B-', [work/'gpB', work/'second-snap', work/'second-smooth']
    return trial+'-', [work/('gp'+trial), work/(trial+'-snap-fit'), work/(trial+'-smooth-fit')]


def metrics(xyz, depth, covered, half):
    if (covered.shape != (320, 320) or covered.dtype != bool or depth.shape != covered.shape
            or not np.isfinite(depth[covered]).all()):
        raise ValueError('incomplete geometry map')
    bad = ~covered | (np.abs(depth) >= half)
    credit = np.where(covered, ((half-abs(depth))/(half-2)).clip(0, 1), 0.)
    values = dict(score=round(100*round(float(credit.mean()), 4), 2),
                  wrong_pct=round(100*round(1-float((~bad).mean()), 4), 2),
                  bad=int(bad.sum()), uncovered=int((~covered).sum()),
                  distant=int((covered & bad).sum()), failed=int(bad.mean() > .10),
                  **areas(xyz, ~bad))
    return bad, values


def changes(before, after):
    old, base = before
    new, result = after
    fixed = int((old & ~new).sum())
    harmed = int((~old & new).sum())
    passed = (result['score'] > base['score'] and fixed >= harmed and
              result['connected_mm2'] >= base['connected_mm2'])
    return dict(repaired=fixed, damaged=harmed,
                passed='baseline' if before is after else str(passed))


def audit(work, trial):
    name = TRIALS[trial]
    prefix, fits = paths(work, trial)
    run = json.loads((fits[0]/'run/report.json').read_bytes())
    if run['growpatch_failed'] or run['solve_cells'] != 102400 or not 0 < run['covered'] <= 1:
        raise ValueError(f'{trial} failed or incomplete GrowPatch')
    case = work/'cases'/name
    seed, k, s = approved(case)
    half = json.loads((case/'case.json').read_bytes())['spacing_vox']/2
    with np.load(case/'arrays.npz', allow_pickle=False) as f:
        p = f['P'].astype(float)
        n = f['N'][s].astype(float).reshape(320, 320, 3)
        if not f['V'][s | k].all():
            raise ValueError('incomplete reference')
    if (seed.shape != (320, 40, 3) or not np.isfinite(p[s | k]).all()
            or not np.isfinite(n).all() or abs(norm(n)-1).max() > 1e-6 or not half > 2):
        raise ValueError('invalid reference geometry')
    xyz = p[s].reshape(320, 320, 3)
    lo, hi = p[s | k].min(0)-100, p[s | k].max(0)+100
    for method, fit in zip(METHODS, fits, strict=True):
        folder = work/(prefix+method)
        with (folder/'scores.csv').open(newline='') as f:
            score, = csv.DictReader(f)
        if (score['case'] != name or score['method'] != method
                or int(score['valid_nodes']) != 102400):
            raise ValueError(f'{trial} wrong score or incomplete placement')
        with np.load(fit/(name+'.npz'), allow_pickle=False) as f:
            q, valid = f['Q'].astype(float), f['VQ']
        if (valid.dtype != bool or not np.array_equal(valid, s | k)
                or not np.isfinite(q[valid]).all() or not np.array_equal(q[k], p[k])
                or hashlib.sha256(q[valid].astype('<f4').tobytes()).hexdigest() != score['xyz_sha256']):
            raise ValueError(f'{trial} {method} invalid registration or changed seed')
        if method == 'growpatch':
            original = q[s]
        distance = norm(q[s]-original)
        if distance.max() > 2:
            raise ValueError(f'{trial} {method} exceeded two voxels')
        with np.load(folder/(name+'.npz'), allow_pickle=False) as f:
            seen = f['covered']
            upstream = metrics(xyz, f['error'], seen, half)
            if not np.array_equal(f['bad'], upstream[0]):
                raise ValueError(f'{trial} {method} inconsistent upstream mask')
        for key, value in upstream[1].items():
            if float(score[key]) != value:
                raise ValueError(f'{trial} {method} inconsistent upstream {key}')
        within = valid & ((q >= lo) & (q <= hi)).all(-1)
        depth, covered = global_errors(q, within, xyz, n)
        independent = metrics(xyz, depth, covered, half)
        if method == 'growpatch':
            prior, reference = upstream, independent
        result = dict(trial=trial, case=name, method=method,
                      coverage_before_placement=run['covered'],
                      max_vox=round(float(distance.max()), 6),
                      global_bad_changes=int((upstream[0] != independent[0]).sum()),
                      global_coverage_changes=int((seen != covered).sum()),
                      **upstream[1], **changes(prior, upstream))
        result.update({'global_'+k: v for k, v in independent[1].items()})
        result.update({'global_'+k: v for k, v in changes(reference, independent).items()})
        yield result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--trials', default='AB', help='e.g. AB or ABCDE')
    args = parser.parse_args()
    if not args.trials or len(set(args.trials)) != len(args.trials) or set(args.trials)-TRIALS.keys():
        parser.error('choose distinct trial letters A through E')
    rows = [row for t in args.trials for row in audit(args.work, t)]
    writer = csv.DictWriter(sys.stdout, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


if __name__ == '__main__':
    main()
