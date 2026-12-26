"""Replay the PHerc. 139 contact distances and inspect the first excursion.

Requires AndreasHad's contact_score.py on PYTHONPATH and the original fibre
file. This reads the locked predictions. No fitting or repair is performed.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from scipy.spatial import cKDTree
import tifffile


def first_run(distances):
    """Start index and sample count of the first strict excursion, if any."""
    above = np.flatnonzero(np.asarray(distances) > 4.5)
    if not above.size:
        return None, 0
    start = int(above[0])
    gaps = np.flatnonzero(np.diff(above) > 1)
    count = int(gaps[0]) + 1 if gaps.size else len(above)
    return start, count


def inspect_patch(patch, fibre, scorer):
    # Use the evaluator's interpolated surface and boundary definitions.
    xyz, _, rim, hole = scorer.dense(patch)
    arclength = np.r_[0., np.cumsum(np.linalg.norm(np.diff(fibre, axis=0), axis=1))]
    samples = np.arange(0., arclength[-1])
    points = np.column_stack([np.interp(samples, arclength, a) for a in fibre.T])
    distance, idx = cKDTree(xyz).query(points)
    exits = np.flatnonzero(rim[idx] & (distance > 1))
    if not exits.size or not exits[0]:
        raise ValueError(f'{patch.name}: expected a walk to the patch edge')
    stop = int(exits[0])
    if np.any(hole[idx[:stop]] & (distance[:stop] > 1)):
        raise ValueError(f'{patch.name}: hole in the walk')
    start, count = first_run(distance[:stop])
    event = 'edge' if start is None else 'over'
    sample = stop - 1 if start is None else start
    mm = sample * scorer.UM / 1000
    return event, mm, count, start is not None and start + count == stop


def run(folder, fibre_path):
    spec = importlib.util.find_spec('contact_score')
    if spec is None or not spec.origin:
        raise ValueError('Put the directory containing contact_score.py on PYTHONPATH')
    if hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest() != (
        '4f7490fe28035526838112b82f8302032f1e0cacb43de56a91e3a6b367b0b698'
    ):
        raise ValueError('Expected the original contact_score.py')
    if hashlib.sha256(fibre_path.read_bytes()).hexdigest() != (
        '738d502d68a7b0ddb92579b78e511924279e6e3b34b7a451efb76b725a162887'
    ):
        raise ValueError('Expected the original fibres12.npz')
    import contact_score as scorer
    lock = json.loads(Path(__file__).with_name('lock.json').read_text())['xyz_sha256']
    rows = []
    with np.load(fibre_path, allow_pickle=False) as fibres:
        for nr in range(1, 13):
            patch = folder / f'{nr:02d}.tifxyz'
            grid = np.stack([tifffile.imread(patch / f'{k}.tif') for k in 'xyz'], axis=-1)
            if hashlib.sha256(grid.tobytes()).hexdigest() != lock[patch.name]:
                raise ValueError(f'{patch.name}: unexpected XYZ digest')
            event, mm, count, until_edge = inspect_patch(patch, fibres[str(nr)], scorer)
            rows.append((nr, event, f'{mm:.2f}', int(mm >= 2), count, int(until_edge)))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['start', 'event', 'mm', 'held_2mm', 'first_run_samples', 'run_to_edge'])
    writer.writerows(rows)
    # The only censored observation is above both middle observations.
    print(f'Held to 2 mm: {sum(r[3] for r in rows)}/12. '
          f'Median: {median(float(r[2]) for r in rows):.2f} mm.', file=sys.stderr)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('patches', type=Path)
    parser.add_argument('fibres', type=Path)
    args = parser.parse_args()
    run(args.patches, args.fibres)
