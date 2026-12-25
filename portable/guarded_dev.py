"""Regenerate the six-cube development diagnostic. See GUARDED.md for usage."""

import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

import ablate
from guarded import guarded
from repair import repair
from scrollgt.fibers.target import load_fiber_target


DEVELOPMENT = (
    's1_00497_01497_03997_256',
    's1_00497_02497_02997_256',
    's1_00997_02497_02997_256',
    's5_03997_01497_03997_256',
    's5_07997_02997_05497_256',
    's5_14997_01497_01497_256',
)


def assess(target, scores, cube):
    skeleton, mask, meta = load_fiber_target(target)
    card = json.loads((scores / 'repair' / f'fibers_{cube}.json').read_text())
    if (meta['target_id'] != card['target'] or card['scoring_version'] != 3
            or card['tolerance'] != 2 or mask.shape != (256,) * 3):
        raise ValueError('Expected a matching 256-cube ScrollGT v3 card at tolerance 2')
    events = ablate.samples(skeleton, mask.shape)
    original = ablate.nearest(mask, events[0])
    cc = ablate.components(mask, original, events)
    ablate.check(cc, card['floors']['floor_connected_components'])

    # A proximity diagnostic for inferred material, independent of instance IDs.
    reference = np.zeros_like(mask)
    reference.ravel()[events[0][events[0] >= 0]] = True

    def evaluate(labels, added):
        if (labels.dtype != np.int32 or added.dtype != bool or np.any(added & mask)
                or not np.array_equal(labels > 0, mask | added)):
            raise ValueError('Foreground invariant failed')
        nearest = ablate.nearest(labels > 0, events[0])
        sample = np.where(nearest < 0, 0, labels.ravel()[nearest])
        metrics = ablate.metrics(sample, *events)
        near_count = 0
        if added.any():
            near_count = np.count_nonzero(ablate.nearest(reference, np.flatnonzero(added)) >= 0)
        return metrics, int(added.sum()), int(near_count)

    base, base_extra, base_near = evaluate(*repair(mask))
    ablate.check(base, card['metrics'])
    labels, added, reasons = guarded(mask)
    result, extra, near = evaluate(labels, added)
    row = dict(cube=cube, proposals=len(reasons))
    for reason in ('same_id', 'too_long', 'third_id', 'accept'):
        row[reason] = reasons.count(reason)
    for key in ('erl', 'erl_merge_penalized', 'merges', 'splits'):
        row.update({f'cc_{key}': cc[key], f'repair_{key}': base[key],
                    f'guarded_{key}': result[key]})
    row.update(repair_added=base_extra, repair_near=base_near,
               guarded_added=extra, guarded_near=near)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path, help='directory containing fibers_* targets')
    parser.add_argument('--scores', type=Path, default=Path('scores'))
    args = parser.parse_args()
    with (args.scores / 'comparison.csv').open(newline='') as stream:
        names = sorted({row['cube'] for row in csv.DictReader(stream)
                        if row['archive_stage'] == 'development'})
    if names != list(DEVELOPMENT):
        parser.error('Development cohort differs from the original six cubes')
    for index, name in enumerate(DEVELOPMENT):
        row = assess(args.data / f'fibers_{name}', args.scores, name)
        if index == 0:
            writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator='\n')
            writer.writeheader()
        writer.writerow(row)
        sys.stdout.flush()


if __name__ == '__main__':
    main()
