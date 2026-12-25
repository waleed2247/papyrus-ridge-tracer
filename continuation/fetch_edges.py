"""Download the exact public Zarr chunks for the PHerc0139 extension experiment."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from edge import approved, bounds, cover, power

BASE = ('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
        'PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/')
EMPTY = bytes(128**3)
ZERO = hashlib.sha256(EMPTY).hexdigest()


def plan(cases, native):
    keys = set()
    for p in sorted(cases.glob('*_extend_*')):
        band, _, _ = approved(p)
        if native and len(band) > 80:
            continue
        level = 0 if native else power(len(band))
        keys.add(f'{level}_.zarray')
        for pos in cover(*bounds(band, level)):
            keys.add('_'.join(map(str, (level, *pos))))
    return keys


def read_chunk(key, expected):
    url = BASE + key.replace('_','/')
    try:
        with urlopen(url, timeout=60) as response:
            if response.status != 200:
                raise IOError('Unexpected HTTP response')
            return response.read(128**3 + 1)
    except HTTPError as exc:
        if exc.code != 404 or expected != ZERO:
            raise
        root = ET.fromstring(exc.read(8192))
        if root.findtext('Code') != 'NoSuchKey' or root.findtext('Key') != url.split('/',3)[3]:
            raise ValueError('Unverified missing chunk') from exc
        return EMPTY


def retrieve(key, expected, cache, offline):
    target = cache / key
    if target.exists() or offline:
        if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Corrupt cache entry {key}')
        return
    for attempt in range(4):
        try:
            data = read_chunk(key, expected)
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f'Unexpected data at {key}')
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as f:
        f.write(data)
    Path(f.name).replace(target)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases',type=Path)
    p.add_argument('cache',type=Path)
    p.add_argument('--native',action='store_true')
    p.add_argument('--offline',action='store_true')
    p.add_argument('--jobs',type=int,default=4)
    a = p.parse_args()
    path = Path(__file__).with_name('native_chunks.json' if a.native else 'chunks.json')
    pins = json.loads(path.read_text())
    if plan(a.cases,a.native) != set(pins):
        p.error('Expected the original set of extension cases')
    a.cache.mkdir(exist_ok=True, parents=True)
    for key in sorted(k for k in pins if k.endswith('.zarray')):
        retrieve(key, pins[key], a.cache, a.offline)
        meta = json.loads((a.cache/key).read_bytes())
        if not (meta['chunks']==[128]*3 and meta['dtype']=='|u1' and meta['fill_value']==0
                and meta['order']=='C' and meta['compressor'] is None and meta['filters'] is None
                and meta['dimension_separator']=='/'):
            raise ValueError('Incorrect Zarr layout')
    keys = sorted(k for k in pins if not k.endswith('.zarray'))
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(lambda k: retrieve(k,pins[k],a.cache,a.offline),keys))
    print(f'Checked {len(keys)} CT chunks including {sum(pins[k]==ZERO for k in keys)} all-zero chunks')


if __name__ == '__main__':
    main()
