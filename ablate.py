"""Compare support and label changes for one repaired ScrollGT cube.

Use the original target, the directory containing labels.npy and added.npz,
and the official scorecard for that prediction. Prints one JSON document.
Diagnostic only. Official values come from scrollgt score-fibers.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from scrollgt.fibers.eval_trace import _resample_fiber
from scrollgt.fibers.target import load_fiber_target


def samples(skeleton, shape):
    """Preserve a break at every skipped sample and end of a stretch."""
    positions, weights, fibers = [], [], []
    for i, fiber in enumerate(skeleton.fibers):
        points, lengths = [], []
        for p, dl in _resample_fiber(fiber.coords, fiber.edges, step=.5):
            points.append((-1, -1, -1) if p is None else p)
            lengths.append(dl)
        points.append((-1, -1, -1))
        lengths.append(0.)
        coords = np.rint(points).astype(np.int32)
        keep = np.all((coords >= 0) & (coords < shape), axis=1)
        loc = np.full(len(coords), -1, np.int32)
        loc[keep] = np.ravel_multi_index(coords[keep].T, shape)
        positions.append(loc)
        weights.append(np.where(keep, lengths, 0.))
        fibers.append(np.full(len(coords), i, np.int32))
    return tuple(np.concatenate(column) for column in (positions, weights, fibers))


def nearest(mask, loc):
    """Find the candidate voxel at distance <=2. SciPy EDT breaks ties X,Y,Z."""
    sites, inverse = np.unique(loc, return_inverse=True)
    offsets = np.mgrid[-2:3, -2:3, -2:3].reshape(3, -1).T
    d2 = (offsets ** 2).sum(1)
    order = np.lexsort((*offsets.T, d2))
    offsets = offsets[order[d2[order] <= 4]]
    result = np.full(len(sites), -1, np.int32)
    start = int(sites[0] == -1)
    for i in range(start, len(sites), 16384):
        sl = slice(i, i + 16384)
        z, y, x = np.unravel_index(sites[sl], mask.shape)
        z, y, x = (v[:, None] + step for v, step in zip((z, y, x), offsets.T))
        valid = ((z >= 0) & (z < mask.shape[0]) & (y >= 0) & (y < mask.shape[1])
                 & (x >= 0) & (x < mask.shape[2]))
        idx = np.ravel_multi_index((z, y, x), mask.shape, mode='clip')
        hit = valid & mask.ravel()[idx]
        first = hit.argmax(axis=1)
        result[sl] = np.where(hit.any(axis=1), idx[np.arange(len(first)), first], -1)
    return result[inverse]


def metrics(labs, loc, lengths, fibers):
    """Collapse maximum positive runs and penalize all runs of a merged ID."""
    change = np.flatnonzero(np.r_[True, labs[1:] != labs[:-1]])
    run = np.add.reduceat(lengths, change)
    valid = (labs[change] > 0) & (run > 0)
    change = change[valid]
    run = run[valid]
    ids = labs[change].astype(np.int64)
    count = int(fibers.max()) + 1
    hits = np.bincount(np.unique(ids * count + fibers[change]) // count)
    stretch = np.cumsum(loc < 0)[change]
    denom = float(lengths.sum())
    return dict(
        erl=round(float((run ** 2).sum()) / denom, 2),
        erl_merge_penalized=round(float((run[hits[ids] == 1] ** 2).sum()) / denom, 2),
        coverage=round(float(run.sum()) / denom, 4),
        merges=int(np.maximum(hits - 1, 0).sum()),
        merged_instances=int((hits > 1).sum()),
        splits=len(run) - len(np.unique(stretch)),
    )


def components(mask, near, events):
    cc, _ = ndi.label(mask, np.ones((3, 3, 3), bool))
    labs = np.where(near < 0, 0, cc.ravel()[near])
    return metrics(labs, *events)


def check(row, reference):
    for k, v in row.items():
        if reference[k] != v:
            raise ValueError(f'{k} mismatch, diagnostic={v}, reference={reference[k]}')


def ablate(target, run, card):
    skeleton, mask, meta = load_fiber_target(target)
    if (card['scoring_version'] != 3 or card['tolerance'] != 2 or
            card['target'] != meta['target_id']):
        raise ValueError('Expected matching ScrollGT v3 scorecard at tolerance 2')
    events = samples(skeleton, mask.shape)
    original = nearest(mask, events[0])
    baseline = components(mask, original, events)
    check(baseline, card['floors']['floor_connected_components'])

    with np.load(run / 'added.npz', allow_pickle=False) as f:
        shape = tuple(f['shape'])
        if shape != mask.shape:
            raise ValueError('Wrong added map shape')
        added = np.unpackbits(f['packed'], count=mask.size).reshape(shape).view(bool)
    if np.any(mask & added):
        raise ValueError('Added voxels overlap original support')
    mask |= added
    del added
    repaired = nearest(mask, events[0])
    new_cc = components(mask, repaired, events)
    if (run / 'labels.npy').exists():
        volume = np.load(run / 'labels.npy', mmap_mode='r', allow_pickle=False)
        if volume.shape != mask.shape or any(
                not np.array_equal(a > 0, b) for a, b in zip(volume, mask)):
            raise ValueError('Repaired foreground mismatch')

        def labels(near):
            return np.where(near < 0, 0, volume.ravel()[near])
    else:
        # Optional space-saving cache of labels[mask] in C order.
        positive = np.load(run / 'positive.npy', allow_pickle=False)
        offsets = np.flatnonzero(mask)
        if positive.shape != offsets.shape or np.any(positive <= 0):
            raise ValueError('Invalid positive-label cache')

        def labels(near):
            return np.where(near < 0, 0, positive[np.searchsorted(offsets, near)])
    fixed = metrics(labels(original), *events)
    full = metrics(labels(repaired), *events)
    check(full, card['metrics'])
    return dict(cube=meta['cube'], split=meta['split'], side=mask.shape[0],
                original_cc=baseline, original_repair_ids=fixed,
                repaired_cc=new_cc, repaired_ids=full)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('target', type=Path)
    cli.add_argument('run', type=Path)
    cli.add_argument('card', type=Path)
    args = cli.parse_args()
    print(json.dumps(ablate(args.target, args.run, json.loads(args.card.read_text())),
                     indent=2))
