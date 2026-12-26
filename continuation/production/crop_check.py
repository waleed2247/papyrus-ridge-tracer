"""Audit the fixed transport crop, five score maps and connected reference area.

Run after scoring. Targets never choose crops. Counts and area include every
target, even where the reference or the prediction left the supported crop.
Pass --expanded to audit the follow-up with the one-chunk extension.
Pass --global-check to compare the evaluator with exhaustive triangle search.
"""
from argparse import ArgumentParser
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import binary_propagation
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from continuous import CASES
from edge import approved
from edge_grid import bounds


def dot(x, y):
    return np.einsum('...i,...i->...', x, y)


def norm(x):
    return np.sqrt(dot(x, x))


def full_quads(mask):
    return mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:]


def areas(target, passed):
    """Sum the physical areas of triangles. Propagate along common quad edges."""
    a, b, c, d = target[:-1, :-1], target[1:, :-1], target[1:, 1:], target[:-1, 1:]
    mm2 = (norm(np.cross(c-a, b-a)) + norm(np.cross(d-a, c-a)))*(.009362**2/2)
    ok = full_quads(passed)
    start = np.zeros_like(ok)
    start[:, 0] = ok[:, 0]
    linked = binary_propagation(start, mask=ok)
    return dict(total_mm2=round(float(mm2.sum()), 6),
                passing_mm2=round(float(mm2[ok].sum()), 6),
                connected_mm2=round(float(mm2[linked].sum()), 6))


def triangle(z, a, b, c):
    """Closest foot on a nondegenerate triangle by edge and half-plane tests."""
    n = np.cross(b-a, c-a)
    nn = dot(n, n)
    if (nn <= 1e-18).any():
        raise ValueError('degenerate triangle')
    result = z - n*(dot(z-a, n)/nn)[:, None]
    edge = np.empty_like(z)
    best = np.full(len(z), np.inf)
    inside = np.ones(len(z), bool)
    for p, q in ((a, b), (b, c), (c, a)):
        line = q-p
        v = z-p
        inside &= dot(np.cross(line, v), n) >= 0
        foot = p + line*(dot(line, v)/dot(line, line)).clip(0, 1)[:, None]
        dist = dot(z-foot, z-foot)
        win = dist < best
        edge[win] = foot[win]
        best[win] = dist[win]
    return np.where(inside[:, None], result, edge)


def global_errors(q, valid, target, normal):
    """Global nearest triangle among all valid quads in the evaluator's box."""
    i, j = np.nonzero(full_quads(valid))
    if not len(i):
        raise ValueError('no valid quads')
    vertices = [q[i, j], q[i+1, j], q[i+1, j+1], q[i, j+1]]
    center = sum(vertices)/4
    radius = max(norm(point-center).max() for point in vertices)
    tree = cKDTree(center)
    # Only vertices on a valid quad provide a guaranteed upper bound.
    used = np.zeros_like(valid)
    for dr in (0, 1):
        for dc in (0, 1):
            used[i+dr, j+dc] = True
    shape = target.shape[:2]
    target = target.reshape(-1, 3)
    normal = normal.reshape(-1, 3)
    upper = cKDTree(q[used]).query(target)[0]
    exact = np.empty_like(target)
    for start in range(0, len(target), 600):
        z = target[start:start+600]
        # A point on a quad cannot be farther from its centroid than radius.
        groups = tree.query_ball_point(z, upper[start:start+len(z)]+radius+1e-8)
        owner = np.repeat(np.arange(len(z)), [len(g) for g in groups])
        indices = np.concatenate(groups)
        a, b, c, d = [x[indices] for x in vertices]
        t = z[owner]
        left = triangle(t, a, b, c)
        right = triangle(t, a, c, d)
        dl, dr = norm(left-t), norm(right-t)
        feet = np.where((dl < dr)[:, None], left, right)
        order = np.lexsort((np.minimum(dl, dr), owner))
        rows, first = np.unique(owner[order], return_index=True)
        if len(rows) != len(z):
            raise ValueError('incomplete triangle search')
        exact[start+rows] = feet[order[first]]
    diff = exact-target
    signed = dot(diff, normal)
    lateral = norm(diff-normal*signed[:, None])
    return signed.reshape(shape), (lateral <= 3).reshape(shape)


def check(cases, fits, scored, row, expanded, global_check):
    name = row['case']
    case = cases/name
    seed, known, target = approved(case)
    if expanded:
        from expand import wider
        lo, hi = wider(seed)
    else:
        lo, hi = bounds(seed, 2)

    # The Level 2 crop is pooled in 2x2x2 cells. Transport requires a further
    # 0.75 tensor voxel between the current site and each interpolator edge.
    limit = (hi-lo+1)//2-1

    def tensor_coords(xyz):
        return ((xyz[..., ::-1]-1.5)/4-lo-.5)/2

    with np.load(case/'arrays.npz', allow_pickle=False) as src:
        ref = src['P'].astype(float)
        normal = src['N'][target].astype(float).reshape(320, 320, 3)
        if not src['V'][known | target].all():
            raise ValueError('missing reference')
    xyz = ref[target].reshape(320, 320, 3)
    with np.load(fits/(name+'.npz'), allow_pickle=False) as src:
        q, v = src['Q'].astype(float), src['VQ']
    if (v.dtype != bool or not v[known].all() or (v & ~(known | target)).any()
            or not np.isfinite(q[v]).all() or not np.array_equal(q[known], ref[known])
            or hashlib.sha256(q[v].astype('<f4').tobytes()).hexdigest() != row['xyz_sha256']):
        raise ValueError('invalid fit, digest or seed')
    valid = v[target].reshape(320, 320)
    if not valid[:, 0].all() or (~valid[:, :-1] & valid[:, 1:]).any():
        raise ValueError('expected contiguous growth in every row')
    length = valid.sum(1)
    last = q[target].reshape(320, 320, 3)[np.arange(320), length-1]
    loc = tensor_coords(xyz)
    outside = ((loc < .75) | (loc >= limit-.75)).any(-1)
    end = tensor_coords(last)
    margin = np.minimum(end-.75, limit-.75-end).min(-1)*8
    norm_delta = float(np.abs(norm(normal)-1).max())
    if norm_delta > 1e-6:
        raise ValueError('nonunit reference normal')

    with np.load(scored/(name+'.npz'), allow_pickle=False) as src:
        bad, covered, error = src['bad'], src['covered'], src['error']
    if any(a.shape != (320, 320) for a in (bad, covered, error)):
        raise ValueError('wrong score shape')
    half = json.loads((case/'case.json').read_text())['spacing_vox']/2
    failed = ~covered | (np.abs(error) >= half)
    if not np.isfinite(error[covered]).all() or not np.array_equal(bad, failed):
        raise ValueError('wrong normal tolerance or nonfinite covered error')
    credits = np.where(covered, ((half-abs(error))/(half-2)).clip(0, 1), 0.)
    stats = dict(valid_nodes=int(valid.sum()), bad=int(bad.sum()),
                 uncovered=int((~covered).sum()), distant=int((bad & covered).sum()),
                 score=round(100*round(float(credits.mean()), 4), 2),
                 wrong_pct=round(100*round(1-float((~bad).mean()), 4), 2),
                 failed=int(bad.mean() > .1), **areas(xyz, ~bad))
    edges = [0, 40, 80, 160, 240, 320]
    for start, end in zip(edges, edges[1:]):
        stats[f'errors_{start}_{end}'] = int(bad[:, start:end].sum())
    for k, val in stats.items():
        if float(row[k]) != val:
            raise ValueError(f'{name} disagrees on {k}')
    result = dict(case=name, completed=int((length == 320).sum()),
                  median_steps=float(np.median(length)),
                  median_margin_vox=round(float(np.median(margin)), 6),
                  outside=int(outside.sum()), outside_bad=int(bad[outside].sum()),
                  inside_bad=int(bad[~outside].sum()), max_normal_deviation=norm_delta,
                  half_spacing_vox=half, **stats)
    if global_check:
        # Same 100-voxel box as the benchmark, different candidate search.
        ref_window = ref[known | target]
        lo_box, hi_box = ref_window.min(0)-100, ref_window.max(0)+100
        within = v & ((q >= lo_box) & (q <= hi_box)).all(-1)
        depth, seen = global_errors(q, within, xyz, normal)
        rejected = ~seen | (np.abs(depth) >= half)
        result.update(global_bad_changes=int((bad != rejected).sum()),
                      global_coverage_changes=int((covered != seen).sum()),
                      global_bad=int(rejected.sum()),
                      global_connected_mm2=areas(xyz, ~rejected)['connected_mm2'])
    return result


def main():
    cli = ArgumentParser(description=__doc__)
    for arg in ('cases', 'fits', 'scored'):
        cli.add_argument(arg, type=Path)
    cli.add_argument('--expanded', action='store_true')
    cli.add_argument('--global-check', action='store_true')
    args = cli.parse_args()
    with (args.scored/'scores.csv').open() as f:
        rows = list(csv.DictReader(f))
    if sorted(r['case'] for r in rows) != CASES:
        raise ValueError('expected all five cases')
    records = [check(args.cases, args.fits, args.scored, r,
                     args.expanded, args.global_check) for r in rows]
    writer = csv.DictWriter(sys.stdout, list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)


if __name__ == '__main__':
    main()
