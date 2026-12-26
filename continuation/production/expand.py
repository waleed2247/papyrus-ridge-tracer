"""Widen the PHerc. 139 CT crop from the approved strip alone.

Usage: expand.py CASES CT CHUNKS_JSON EXTRA [DEST] [--offline]
Without DEST this fetches and verifies the additional Level 2 chunks only.
With DEST it also runs the unchanged transport solver on all five cases.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from continuous import CASES, emit
from edge import approved
from edge_grid import bounds, cover, frame
from fetch_edges import retrieve, ZERO


def wider(band):
    """Keep the original tensor sampling phase and add one chunk on each side."""
    if band.shape != (320, 40, 3):
        raise ValueError('expected a 320 by 40 approved strip')
    lo, hi = bounds(band, 2)
    axis = int(np.argmax(np.abs(frame(band)[2][::-1])))
    lo[axis] -= 128
    hi[axis] += 128
    if (lo < 0).any() or (hi >= [5244, 1656, 1656]).any():
        raise ValueError('expanded crop outside PHerc. 139 Level 2')
    return lo, hi


def key(pos):
    return '_'.join(map(str, (2, *pos)))


def inventory(cases):
    if sorted(p.name for p in cases.glob('*_extend_*_s320__*')) != CASES:
        raise ValueError('unexpected case inventory')
    jobs = {name: approved(cases/name) for name in CASES}
    original, expanded = set(), set()
    for band, _, _ in jobs.values():
        original.update(map(key, cover(*bounds(band, 2))))
        expanded.update(map(key, cover(*wider(band))))
    if len(original) != 278 or len(expanded) != 406 or not original <= expanded:
        raise ValueError('unexpected seed-based chunk sets')
    return jobs, expanded


def volume(band, ct, base, extra, pins):
    lo, hi = wider(band)
    crop = np.empty(tuple(hi-lo+1), np.uint8)
    for pos in cover(lo, hi):
        name = key(pos)
        path, expected = (ct/name, base[name]) if name in base else (extra/name, pins[name])
        raw = path.read_bytes()
        if len(raw) != 128**3 or hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('incorrect CT chunk ' + name)
        data = np.frombuffer(raw, np.uint8).reshape(128, 128, 128)
        origin = np.asarray(pos)*128
        a = np.maximum(lo, origin)
        b = np.minimum(hi+1, origin+128)
        crop[tuple(map(slice, a-lo, b-lo))] = data[tuple(map(slice, a-origin, b-origin))]
    return crop, lo, 4


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ('cases', 'ct', 'pins', 'extra'):
        cli.add_argument(name, type=Path)
    cli.add_argument('dest', type=Path, nargs='?')
    cli.add_argument('--offline', action='store_true')
    cli.add_argument('--jobs', type=int, default=4)
    args = cli.parse_args()
    base = json.loads(args.pins.read_bytes())
    pins = json.loads((HERE/'extra.json').read_bytes())
    jobs, keys = inventory(args.cases)
    if len(pins) != 104 or keys-base.keys() != pins.keys():
        raise ValueError('additional pins disagree with the approved strips')
    if args.extra.resolve() == args.ct.resolve():
        raise ValueError('keep extra chunks separate from the original cache')
    args.extra.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda k: retrieve(k, pins[k], args.extra, args.offline), sorted(pins)))
    empty = sum(v == ZERO for v in pins.values())
    print(f'Verified {len(pins)} additional chunks, {empty} all zero', flush=True)
    if args.dest is None:
        return

    from transport import solve
    args.dest.mkdir(parents=True)
    for name, (band, known, target) in jobs.items():
        crop, lo, factor = volume(band, args.ct, base, args.extra, pins)
        extension, valid = solve(band, crop, lo, factor)
        emit(args.dest, name, known, target, band, extension, valid)
        del crop


if __name__ == '__main__':
    main()
