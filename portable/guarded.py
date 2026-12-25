"""Conservative bridge selection on the original Ridge Repair proposals."""

import argparse
import csv
from pathlib import Path

import numpy as np

from repair import coalesce, load_mask, match_tips, split_contacts, tracks


def decision(labels, line):
    """Evaluate a match_tips proposal using pre-bridge instance IDs only."""
    path = labels[tuple(line.T)]
    start, end = path[0], path[-1]
    if start <= 0 or end <= 0:
        raise ValueError('Bridge endpoints must have positive IDs')
    if start == end:
        return 'same_id'
    delta = line[-1].astype(np.int64) - line[0].astype(np.int64)
    if delta @ delta > 24 ** 2:
        return 'too_long'
    if np.any((path > 0) & (path != start) & (path != end)):
        return 'third_id'
    return 'accept'


def guarded(mask):
    """Return provisional IDs, inferred voxels and one decision per proposal."""
    if (mask.dtype != bool or mask.ndim != 3
            or min(mask.shape) < 1 or max(mask.shape) > 512):
        raise ValueError('Expected a nonempty Boolean ZYX volume up to 512 per axis')
    p, l = tracks(mask)
    labels = split_contacts(mask)
    if not len(p):
        return labels, np.zeros_like(mask), []

    order = np.argsort(l, kind='stable')
    points, chain = p[order], l[order]
    path = labels[tuple(points.T)]
    same = chain[1:] == chain[:-1]
    labels = coalesce(labels, path[:-1][same], path[1:][same])
    proposals = match_tips(np.split(points, np.where(~same)[0] + 1))
    # All decisions see the same frozen labels. Do not rematch rejected tips.
    reasons = [decision(labels, line) for line in proposals]
    bridges = [line for line, why in zip(proposals, reasons) if why == 'accept']
    if not bridges:
        return labels, np.zeros_like(mask), reasons

    start = labels[tuple(np.array([b[0] for b in bridges]).T)]
    end = labels[tuple(np.array([b[-1] for b in bridges]).T)]
    labels = coalesce(labels, start, end)
    offsets = np.mgrid[-2:3, -2:3, -2:3].reshape(3, -1).T
    offsets = offsets[(offsets ** 2).sum(1) <= 2.5 ** 2]
    for line in bridges:
        tube = (line[:, None, :] + offsets).reshape(-1, 3)
        tube = tube[((tube >= 0) & (tube < labels.shape)).all(1)]
        tube = tube[labels[tuple(tube.T)] == 0]
        labels[tuple(tube.T)] = labels[tuple(line[0])]
    return labels, (labels > 0) & ~mask, reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mask', type=Path)
    parser.add_argument('out', type=Path, help='a new output directory')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Use a fresh output directory')
    mask = load_mask(args.mask)
    labels, added, reasons = guarded(mask)
    if labels.dtype != np.int32 or not np.array_equal(labels > 0, mask | added):
        raise RuntimeError('Unexpected label type or foreground change')
    args.out.mkdir(parents=True, exist_ok=False)
    np.save(args.out / 'labels.npy', labels, allow_pickle=False)
    np.savez_compressed(args.out / 'added.npz', shape=added.shape,
                        packed=np.packbits(added))
    with (args.out / 'decisions.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['proposal_index', 'decision'])
        writer.writerows(enumerate(reasons))
    print('original', int(mask.sum()), 'added', int(added.sum()),
          'accepted', reasons.count('accept'), 'of', len(reasons))


if __name__ == '__main__':
    main()
