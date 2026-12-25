"""Post hoc analysis of frozen queue results. No fitting or candidate changes."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import resource

import numpy as np
from scipy.spatial import cKDTree

from center_inputs import INDEX, ROOT, HASHES, verify, parse_nml
from evaluate import sample, load_fiber_target
from fetch_ct import load_ct
from recenter import candidates


def scores(tag):
    return json.loads((ROOT / 'scores' / (tag+'.json')).read_text())


PROFILES = scores('profiles')
PRIORITY = scores('priority')
CENTERS = scores('centers')
REVIEW = scores('review')


def group(n):
    entry = INDEX[n]
    split = 'dev' if entry['archive_stage'] == 'development' else entry['split']
    return f"{n[:2]}_{entry['side']}_{split}"


def refs(gt, side):
    # Reproduce evaluate.reference. Keep samples just outside the box
    # separately to diagnose the effect of clipping on endpoint tests.
    inside, outside = [], []
    ids, other = [], []
    for j, f in enumerate(gt.fibers):
        if not len(f.edges):
            continue
        pts = np.unique(np.vstack((sample(f.coords, f.edges), f.coords)), axis=0)
        dist = np.minimum(pts, side-1-pts).min(1)
        sel = dist >= 0
        inside.append(pts[sel])
        ids.append(np.full(sel.sum(), j))
        halo = (~sel) & (dist >= -4)
        outside.append(pts[halo])
        other.append(np.full(halo.sum(), j))
    pts = np.vstack(inside)
    owners = np.concatenate(ids)
    full = np.vstack([pts] + outside)
    owners_full = np.concatenate([owners] + other)
    return (cKDTree(pts), owners), (cKDTree(full), owners_full)


def classify(ref, xyz):
    tree, ids = ref
    d, idx = tree.query(xyz, k=2)
    owner = ids[idx[:, 0]].copy()
    for j in np.flatnonzero(np.isclose(d[:, 0], d[:, 1], rtol=0, atol=1e-9)):
        near = tree.query_ball_point(xyz[j], d[j, 0]+1e-9)
        if np.any(ids[near] != owner[j]):
            owner[j] = -1
    delta = tree.data[idx[:, 0]]-xyz
    d = d[:, 0]
    ends = np.array([0, len(xyz)-1])
    result = {}
    for r in (2, 4):
        near = d <= r
        own = (owner == owner[0]) & (owner >= 0)
        ok = near & own
        if not near[ends].all():
            why = 'one_far' if near[ends].any() else 'both_far'
        elif np.any(owner[ends] < 0):
            why = 'endpoint_tie'
        elif not own[-1]:
            why = 'different_ids'
        elif ok.mean() >= .90:
            why = 'pass'
        elif near.mean() < .90:
            why = 'interior_far'
        else:
            why = 'interior_ids'
        result[f'why{r}'] = why
        result[f'any{r}'] = int(near[ends].all() and near.mean() >= .9)
        if r == 2:
            result['identity2'] = int(own[ends].all() and own.mean() >= .90)
            result['agree2'] = int(ok[ends].all())
            result['near2'] = round(near.mean(), 5)
            result['owner_rate'] = round(own.mean(), 5)
            result['min_radius'] = round(max(d[0], d[-1], np.sort(d)[int(np.ceil(.9*len(d)))-1]), 4)
            result['median_dist'] = round(np.median(d), 4)
            result['end_dist'] = round(max(d[0], d[-1]), 4)
            result['mean_error'] = round(np.linalg.norm(delta.mean(0)), 4)
    return result


def endpoint_bound(ref, xyz, side):
    """Necessary endpoint conditions for any move inside the original cells."""
    tree, identities = ref
    sets = []
    for p in xyz[[0, -1]]:
        nearby = tree.query_ball_point(p, 2 + np.sqrt(3) * .49 + 1e-9)
        coords = tree.data[nearby]
        closest = np.clip(coords, np.maximum(0., p-.49), np.minimum(side-1., p+.49))
        valid = np.linalg.norm(closest-coords, axis=1) <= 2 + 1e-9
        sets.append(set(identities[nearby][valid]))
    return int(bool(sets[0] & sets[1]))


def diagnose(name, gt_root, ct_root, nml_root):
    path = nml_root / (name+'.nml')
    cube = gt_root / 'data' / ('fibers_'+name)
    for f, sha in INDEX[name]['inputs'].items():
        verify(cube/f, sha)
    verify(path, HASHES[name])
    gt, mask, meta = load_fiber_target(cube)
    ct = load_ct(ct_root, name)
    seeds = parse_nml(path, origin_zyx=tuple(meta['origin_zyx']))
    side = INDEX[name]['side']
    ref, halo = refs(gt, side)
    ranks = {k: {sid: i+1 for i, sid in enumerate(row['order'])}
             for k, row in PROFILES[name]['methods'].items()}
    output = []
    for f in seeds.fibers:
        endpoints = f.coords[[0,-1]]
        zyx = endpoints[1]-endpoints[0]
        span = np.linalg.norm(zyx)
        if span < 50:
            continue
        row = dict(cube=name, cohort=group(name), seed=f.id,
                   label=int(re.search(r'id=(\d+)', f.name)[1]),
                   span=round(span, 4), direction='zyx'[np.argmax(abs(zyx))],
                   axial=round(abs(zyx[0])/span, 5),
                   boundary=int(np.minimum(endpoints, side-1-endpoints).min()))
        for k in ranks:
            row[k+'_rank'] = ranks[k].get(f.id, 0)
        original = sample(f.coords, f.edges)
        unrefined = classify(ref, original)
        row['possible_endpoints'] = endpoint_bound(ref, original, side)
        # At fixed interpolation fractions every sample moves by <=sqrt(3)*.49.
        # This bound ignores identity switches, ties, and simultaneous feasibility.
        radius = 2 + .49 * np.sqrt(3) + 1e-9
        row['possible_fixed'] = int(bool(row['possible_endpoints'])
                                    and np.mean(ref[0].query(original)[0] <= radius) >= .9)
        for r in (2, 4):
            row[f'original{r}'] = int(unrefined[f'why{r}'] == 'pass')
        refined = candidates(f.coords, mask.view('u1'), ct)['combined']
        if not np.array_equal(np.rint(refined), f.coords):
            raise ValueError('Invalid refinement')
        xyz = sample(refined, f.edges)
        row.update(classify(ref, xyz))
        if row['why2']=='pass' and not row['possible_endpoints']:
            raise ValueError('endpoint upper bound contradicted')
        if np.minimum(xyz, side-1-xyz).min() <= 4:
            extra = classify(halo, xyz)
        else:
            extra = row
        for r in (2,4):
            row[f'halo{r}'] = int(extra[f'why{r}'] == 'pass')
        output.append(row)
    if len(output) != CENTERS[name]['n'] or len(seeds.fibers) != REVIEW[name]['all_seeds']['n']:
        raise ValueError('Population mismatch')
    for r in (2, 4):
        key = f'both90_at{r}'
        for method, field, hit in (('original', f'original{r}', 1), ('combined', f'why{r}', 'pass')):
            if sum(q[field] == hit for q in output) != CENTERS[name]['counts'][method][key]:
                raise ValueError('Full outcome mismatch')
        for prefix, budget in (('ten', 10), ('fifty', 50)):
            for k in ranks:
                top = [q for q in output if 0 < q[k+'_rank'] <= budget]
                frozen = PROFILES[name]['methods'][k][prefix]
                if len(top) != frozen['n'] or sum(q[f'original{r}'] for q in top) != frozen[key]:
                    raise ValueError('Original selection mismatch')
                if k == 'ct' and sum(q[f'why{r}']=='pass' for q in top) != PRIORITY[name][prefix][key]['count']:
                    raise ValueError('Refined selection mismatch')
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('gt', type=Path)
    p.add_argument('ct', type=Path)
    p.add_argument('nml', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('cubes', nargs='*')
    args = p.parse_args()
    args.out.mkdir(exist_ok=True)
    for name in args.cubes or sorted(INDEX, key=lambda n: ('s5' not in n, n)):
        target = args.out / (name+'.csv')
        if target.exists():
            raise FileExistsError(target)
        rows = diagnose(name, args.gt, args.ct, args.nml)
        with target.open('x', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        print(name, len(rows), Counter(q['why2'] for q in rows if 0 < q['ct_rank'] <= 10),
              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)


if __name__ == '__main__':
    main()
