"""Exercise the proposal CLI on the two prespecified typical public mesh tiles.

Usage: python check.py WORKSPACE WORKSPACE/tiles
Only temporary copies are edited. This tests data handling, not operator review.
"""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import tifffile

from evaluate import receipt
from propose import safety

HERE = Path(__file__).resolve().parent
SCANS = {'paris': ('20230205180739', 7.91), 'interior': ('20251217075048', 2.399)}
FILES = ('meta.json', 'x.tif', 'y.tif', 'z.tif')


def require(condition, why):
    if not condition:
        raise AssertionError(why)


def hashes(directory):
    return {p.relative_to(directory): sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob('*') if p.is_file()}


def load(tiles, name):
    return np.load(tiles/(name+'.npy'), mmap_mode='r', allow_pickle=False)


def read_xyz(folder):
    return np.stack([tifffile.imread(folder/(axis+'.tif')) for axis in 'xyz'], axis=-1)


def example(root, tiles, tmp, group, sites, info):
    scan, pitch = SCANS[group]
    i = info['id']
    site = sites[i]
    require({**site, 'id': i} == info, 'example differs from indexed site')
    source = root/'meshgp'/site['segment'] if group == 'paris' else root/'mesh1667'
    r, c = int(site['row']), int(site['column'])
    center = (r+5, c+5)
    patch = load(tiles, group)[i]
    folder = tmp/(group+'.tifxyz')
    folder.mkdir()
    for name in FILES:
        shutil.copyfile(source/name, folder/name)
    require(np.array_equal(read_xyz(folder)[r:r+11,c:c+11], patch), 'source tile mismatch')
    base = [sys.executable, '-B', str(HERE/'propose.py'), str(folder)]
    flags = ['--center', *map(str, center), '--scan', scan, '--level', '0',
             '--pitch-um', str(pitch), '--checked-rim']
    guide = ['--guide', *map(str, patch[5,5].astype(float))]

    def invoke(out, args, refusal=None, options=None):
        prior = hashes(out) if out.exists() else None
        cmd = [*base, str(out), *(flags if options is None else options), *args]
        result = subprocess.run(cmd, text=True, capture_output=True)
        if refusal:
            require(result.returncode != 0 and refusal in result.stderr,
                    f'expected refusal {refusal!r}, got {result.stderr}')
            require(hashes(out) == prior if prior is not None else not out.exists(),
                    'refusal modified output')
            return
        require(result.returncode == 0, result.stderr)
        log = json.loads((out/'review.json').read_text())
        require(json.loads(result.stdout) == log, 'printed and saved receipts differ')
        require(log['source_center_rc'] == list(center) and log['scan'] == scan
                and log['level'] == 0 and log['um_per_voxel'] == pitch,
                'wrong output location or frame')
        return log

    def confirm(label, replacing, guided):
        out = tmp/(group+'-'+label)
        args = (['--replace'] if replacing else []) + (guide if guided else [])
        log = invoke(out, args)
        expected = patch.copy()
        expected[2:9,2:9] = load(tiles, f'{group}-ridge-{int(guided)}')[i]
        candidate = read_xyz(out/'candidate.tifxyz')
        require(candidate.dtype == np.float32 and np.array_equal(candidate, expected),
                'export differs from frozen interior or fixed rim')
        require(log['valid_interior_replaced'] == (49 if replacing else 0),
                'wrong replacement count')
        require(log['candidate_xyz_sha256'] == sha256(candidate.astype('<f4').tobytes()).hexdigest(),
                'wrong candidate digest')
        if guided:
            require(np.array_equal(candidate[5,5], patch[5,5]), 'guide changed')
        return out

    before = hashes(folder)
    refuse = tmp/'must-not-appear'
    for option, wrong in [('--pitch-um', str(pitch*4)), ('--level', '2')]:
        options = flags.copy()
        options[flags.index(option)+1] = wrong
        invoke(refuse, ['--replace'], 'native level 0', options)
    invoke(refuse, [], 'interior contains data')
    original_out = confirm('replace', True, False)
    invoke(original_out, ['--replace'], 'new folder')
    confirm('replace-guide', True, True)
    require(hashes(folder) == before, 'CLI modified intact input')

    # A protected pixel must veto even an explicit replacement.
    mask = np.ones(tifffile.imread(folder/'x.tif').shape, dtype=np.uint8)
    mask[center] = 0
    tifffile.imwrite(folder/'mask.tif', mask, metadata=None)
    protected = hashes(folder)
    invoke(refuse, ['--replace'], 'protected mask')
    require(hashes(folder) == protected, 'CLI modified protected input')
    (folder/'mask.tif').unlink()

    # Create an actual missing region on disk, preserving all other real vertices.
    for axis in 'xyz':
        path = folder/(axis+'.tif')
        plane = tifffile.imread(path)
        plane[r+2:r+9,c+2:c+9] = -1
        tifffile.imwrite(path, plane, metadata=None)
    before = hashes(folder)
    confirm('missing', False, False)
    confirm('missing-guide', False, True)
    invoke(refuse, ['--guide', '-1', '-1', '-1'], 'unknown point')
    require(hashes(folder) == before, 'CLI modified masked input')

    # Remove one known corner. All three axes use the native missing sentinel.
    for axis in 'xyz':
        path = folder/(axis+'.tif')
        plane = tifffile.imread(path)
        plane[r,c] = -1
        tifffile.imwrite(path, plane, metadata=None)
    before = hashes(folder)
    invoke(refuse, [], 'unknown point')
    require(hashes(folder) == before, 'CLI modified bad-rim input')
    print(group, 'typical tile', i, '4 exact exports and 7 expected refusals', flush=True)


def audit(tiles, group):
    """Apply the post hoc geometry checks without changing any frozen decision."""
    reference = load(tiles, group)
    predicted = load(tiles, group+'-ridge-0')
    pitch = SCANS[group][1]
    reasons = Counter()
    rejected = np.zeros(len(reference), bool)
    for i, (tile, fill) in enumerate(zip(reference, predicted, strict=True)):
        out = tile.copy()
        out[2:9,2:9] = fill
        try:
            safety(out, pitch)
        except ValueError as e:
            rejected[i] = True
            reasons[str(e)] += 1
    diff = predicted.astype(float)-reference[:,2:9,2:9]
    maximum = np.linalg.norm(diff, axis=-1).max(axis=(1,2))*pitch
    report = {'windows': len(reference), 'rejected': int(sum(reasons.values())),
              'reasons': dict(reasons), 'rejected_pass38': int((rejected & (maximum<=38)).sum()),
              'over100': int((maximum>100).sum()),
              'rejected_over100': int((rejected & (maximum>100)).sum()),
              'accepted_over100': int((~rejected & (maximum>100)).sum())}
    print(group, 'post hoc geometry check', json.dumps(report, sort_keys=True), flush=True)
    return report


def main(root, tiles):
    locked = json.loads((HERE/'lock.json').read_text())
    require(receipt(tiles) == locked, 'use the original locked run')
    results = json.loads((tiles/'results.json').read_text())
    with (tiles/'index.csv').open() as f:
        rows = list(csv.DictReader(f))
    with TemporaryDirectory() as directory:
        for group in SCANS:
            example(root, tiles, Path(directory), group, [r for r in rows if r['set']==group],
                    results[group]['0']['examples']['typical'])
    reports = {key: audit(tiles, key) for key in SCANS}
    for group, expected in [('paris', (5,1,57,0,57)), ('interior', (8,2,57,3,54))]:
        fields = ('rejected','rejected_pass38','over100','rejected_over100','accepted_over100')
        require(tuple(reports[group][k] for k in fields) == expected, 'geometry check changed')
    print('Checks passed. Geometry checks alone leave 111 of 114 errors over 100 micrometres.')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('python check.py WORKSPACE WORKSPACE/tiles')
    main(*map(Path, sys.argv[1:]))
