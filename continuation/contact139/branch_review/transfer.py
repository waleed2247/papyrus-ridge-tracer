"""Frozen 78-place transfer. Run predict before score. See TRANSFER.md."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import requests

import branch
import sections as s

LIST_SHA = '6d0ed33ea7735498b9475240aa83a0689616e3448d1ee9f54bc902ec7e9a304a'
INPUT = {'0139': '8f9079afd675e0b047f2d2443d0a9c506ac8fdb76a9edb608471413f6486092b',
         '1451': '18088f172118bcb5aa3cf151ec454ac4f67224bbf38131fb475db2e36956bada'}
VOLUMES = {'0139': (s.SOURCE, s.SHAPE),
           '1451': (s.SOURCE.replace('PHerc0139', 'PHerc1451').replace(
               '20260102150214', '20260319101107'), (29972,10406,10406))}
COUNT = {'0139': 57, '1451': 21}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inputs(root, scan):
    path = root / ('PHerc' + scan + '_new.csv')
    check(digest(path) == INPUT[scan], 'wrong transfer input')
    sites = dict(s.rows(path, False))
    check(len(sites) == COUNT[scan], 'incomplete sites')
    return sites


def extent(pts):
    """Keep the original view when it fits. Invalid geometry abstains."""
    try:
        s.frame(pts)
        return 300
    except ValueError:
        try:
            marks = s.frame(pts, 900)[2][1:]
        except ValueError:
            return 0
        return 2 * int(np.ceil((marks[:, 0].max() + 50) / 2))


def acquire(dest, sites, scan, workers):
    url, shape = VOLUMES[scan]
    response = requests.get(url + '.zarray', timeout=40)
    response.raise_for_status()
    meta = response.json()
    expected = dict(shape=list(shape), dtype='|u1', chunks=[128]*3, order='C',
                    compressor=None, filters=None, dimension_separator='/')
    check(all(meta[k] == v for k, v in expected.items()), 'unexpected Zarr metadata')
    tasks = sorted({k for pts in sites.values() if extent(pts)
                    for k in s.chunks(pts, extent(pts), shape)})
    cache = dest / 'chunks'
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(workers) as pool:
        pins = dict(zip(map(s.name, tasks), pool.map(lambda k: s.fetch(cache,k,url), tasks)))
    file = dest / 'pins.json'
    file.write_text(json.dumps(pins, sort_keys=True) + '\n')
    print(scan, len(pins), 'chunks', digest(file), flush=True)
    return pins


def predict(root, out, workers=8):
    records = []
    for scan, (_, shape) in VOLUMES.items():
        dest = out / scan
        sites = inputs(root, scan)
        pins = acquire(dest, sites, scan, workers)
        for place, pts in sites.items():
            length = extent(pts)
            rec = dict(scan=scan, place=place, length=length, call='none')
            if length:
                ct, uv = s.sample(pts, dest / 'chunks', pins, length, shape)
                fit = branch.predict(ct, uv, length)
                rec.update(fit, section_sha256=sha256(ct.astype('<f4').tobytes()).hexdigest())
                if fit['strong']:
                    rec['call'] = fit['vote']
            records.append(rec)
            print(scan, place, length, flush=True)
    file = out / 'predictions.json'
    with file.open('x') as f:
        f.write(json.dumps(records, sort_keys=True, separators=(',', ':')) + '\n')
    print('predictions', digest(file), flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('python transfer.py INPUT_DIR RUN_DIR')
    predict(*map(Path, sys.argv[1:]))
