"""Feed one raw CT crop at a time into the frozen trial, recording the input hashes."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import gc
import json
import time
import numpy as np

from contact_ct import BLOCK, blocks, box, digest, read_remote
from trial import pair, write_record


def crop(seed, level, pool):
    lo, hi = box(seed, level)
    arr = np.empty(hi-lo+1, dtype='u1')

    def fetch(item):
        name, origin = item
        for attempt in range(5):
            try:
                data = read_remote(name)
                break
            except OSError:
                if attempt == 4:
                    raise
                time.sleep(2**attempt)
        cube = np.frombuffer(data, dtype='u1').reshape((BLOCK,)*3)
        a, b = np.maximum(lo, origin), np.minimum(hi+1, origin+BLOCK)
        arr[tuple(map(slice, a-lo, b-lo))] = cube[tuple(map(slice, a-origin, b-origin))]
        return name, digest(data)

    keys = dict(pool.map(fetch, blocks(lo, hi, level)))
    return (arr, lo, 2**level), keys


def acquire(seed, pool):
    t = time.perf_counter()
    c, h1 = crop(seed, 1, pool)
    f, h0 = crop(seed, 0, pool)
    return c, f, h1 | h0, time.perf_counter()-t


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('starts', type=Path)
    cli.add_argument('dest', type=Path)
    cli.add_argument('--jobs', type=int, default=12)
    args = cli.parse_args()
    args.dest.mkdir(exist_ok=True)
    with args.starts.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    frozen = args.dest/'starts.sha256'
    pin = digest(args.starts.read_bytes())
    if frozen.exists() and frozen.read_text() != pin:
        raise ValueError('Changed starts')
    frozen.write_text(pin)
    todo = []
    for i, row in enumerate(rows, 1):
        if i != int(row['nr']):
            raise ValueError('Out of order')
        if not (args.dest/f'{i:02d}.json').exists():
            todo.append((i, np.array([int(row[k]) for k in 'xyz'])))
    with ThreadPoolExecutor(args.jobs) as pool, ThreadPoolExecutor(1) as loader:
        for j, (i, seed) in enumerate(todo):
            if j == 0:
                future = loader.submit(acquire, seed, pool)
            coarse, fine, keys, wait = future.result()
            del future
            print('CT', i, len(keys), round(wait, 1), flush=True)
            if j+1 < len(todo):
                future = loader.submit(acquire, todo[j+1][1], pool)
            with TemporaryDirectory(dir=args.dest) as tmp:
                tmp = Path(tmp)
                r = pair(seed, coarse, fine, tmp, i)
                r['fetch_seconds'] = wait
                r['ct'] = keys
                for name in ('base', 'recovered'):
                    (args.dest/name).mkdir(exist_ok=True)
                    q = tmp/name/f'{i:02d}.tifxyz'
                    target = args.dest/name/q.name
                    if target.exists():
                        if any((target/p.name).read_bytes()!=p.read_bytes() for p in q.iterdir()):
                            raise ValueError('Partial output differs')
                    else:
                        q.rename(target)
                record = tmp/f'{i:02d}.json'
                write_record(record, r)
                record.rename(args.dest/record.name)
                print('Fitted', i, round(r['baseline_s'], 2), round(r['recovery_s'], 2), flush=True)
            del coarse, fine
            gc.collect()


if __name__ == '__main__':
    main()
