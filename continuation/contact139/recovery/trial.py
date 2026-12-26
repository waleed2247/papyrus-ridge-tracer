"""Blind paired fitting. Run with the parent contact139 folder on PYTHONPATH."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import time

import numpy as np
import audit
from contact_ct import load
from fit import check_write
from recover import recover
from surface import model


def assess(q, seed):
    return audit.geometry(q.astype(float), (q > 0).all(-1), seed)


def pair(seed, coarse, fine, dest, nr):
    tick = time.perf_counter()
    base, _ = model(seed, coarse, fine)
    base_s = time.perf_counter()-tick
    orig = assess(base, seed)
    tick = time.perf_counter()
    edit = recover(seed, base, coarse, fine)
    delta_s = time.perf_counter()-tick
    if not np.array_equal(edit[..., 0] > 0, base[..., 0] > 0):
        raise ValueError('Changed support')
    stats = assess(edit, seed)
    refused = bool(stats['edge_vox_max'] > 13 or stats['max_dihedral_deg'] > 55
                   or stats['p99_dihedral_deg'] > 20)
    q = base if refused else edit
    record = dict(nr=nr, refused=refused, baseline_s=base_s, recovery_s=delta_s,
                  before=orig, proposed=stats, changed=int(np.any(q != base, axis=2).sum()),
                  max_shift=float(np.max(np.linalg.norm(q-base, axis=2))))
    for name, arr in [('base', base), ('recovered', q)]:
        folder = dest/name/f'{nr:02d}.tifxyz'
        folder.parent.mkdir(exist_ok=True)
        record[name] = check_write(folder, seed, arr)
        _, _, key = audit.read(folder, nr, seed)
        if key != record[name]:
            raise ValueError('Round trip changed geometry')
    return record


def write_record(path, record):
    with path.open('x') as f:
        json.dump(record, f, sort_keys=True, indent=2, default=lambda v: v.item(), allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('starts', 'cache', 'out'):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    a.out.mkdir()
    with a.starts.open(encoding='utf-8-sig') as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            if int(row['nr']) != i:
                raise ValueError('Unexpected start order')
            seed = np.array([int(row[k]) for k in 'xyz'])
            r = pair(seed, load(a.cache, seed, 1), load(a.cache, seed, 0), a.out, i)
            write_record(a.out/f'{i:02d}.json', r)
            print(i, r['base'], r['recovered'], r['refused'], flush=True)
