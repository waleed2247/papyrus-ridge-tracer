"""Download and verify the fixed PHerc. 139 v22 SQLite main file, excluding the live WAL.

Use this only in the selection/scoring environment. Avoid exposing labels to a fitter.
Run on Linux with requests and at least 1.3 GB of free space in the destination.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import sqlite3
import threading
import time

import requests

URL = ('https://dl.ash2txt.org/other/annotators/fibers_db/PHerc0139/'
       'objects-hosted-v22.vcobj')
SIZE = 1260105728
ETAG = '"6b2c5333-4b1bb000"'
SHA256 = '707f4060f83272addcfec94e5475ea3640e5e1274dddc3862fd7bc8b450304c9'
STRIDE = 8 * 1024**2
LOCAL = threading.local()


def fetch(fd, start):
    if not hasattr(LOCAL, 'client'):
        LOCAL.client = requests.Session()
    end = min(SIZE, start + STRIDE) - 1
    headers = {'Range': f'bytes={start}-{end}', 'Accept-Encoding': 'identity'}
    for attempt in range(5):
        try:
            with LOCAL.client.get(URL, headers=headers, stream=True, timeout=(15, 90)) as r:
                r.raise_for_status()
                if (r.status_code != 206 or r.headers.get('ETag') != ETAG or
                        r.headers.get('Content-Range') != f'bytes {start}-{end}/{SIZE}'):
                    raise ValueError(f'Wrong snapshot or range for {start}: {r.status_code}, '
                                     f'{r.headers.get("Content-Range")}, {r.headers.get("ETag")}')
                pos = start
                for chunk in r.iter_content(256*1024):
                    n = len(chunk)
                    if pos+n > end+1 or os.pwrite(fd, chunk, pos) != n:
                        raise IOError('Wrong length or short write')
                    pos += n
                if pos != end+1:
                    raise IOError('Truncated response')
            return
        except OSError as exc:
            if attempt == 4:
                raise
            print('retry', start, type(exc).__name__, flush=True)
            time.sleep(2**attempt)


def verify(path):
    if path.stat().st_size != SIZE:
        raise ValueError('Unexpected size')
    with path.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    if SHA256 is not None and digest != SHA256:
        raise ValueError('Database SHA-256 mismatch')
    db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
    try:
        if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise ValueError('SQLite quick_check failed')
    finally:
        db.close()
    return digest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    p.add_argument('--jobs', type=int, default=8, choices=range(1, 9))
    a = p.parse_args()
    if a.file.exists():
        print(verify(a.file), a.file)
        return
    tmp = a.file.with_name(a.file.name+'.partial')
    offsets = range(0, SIZE, STRIDE)
    with tmp.open('xb') as stream:
        stream.truncate(SIZE)
        with ThreadPoolExecutor(a.jobs) as pool:
            for i, _ in enumerate(pool.map(lambda k: fetch(stream.fileno(), k), offsets), 1):
                if i % 8 == 0 or i == 1 or i == len(offsets):
                    print(i, '/', len(offsets), flush=True)
    digest = verify(tmp)
    os.link(tmp, a.file)
    tmp.unlink()
    print(digest, a.file)


if __name__ == '__main__':
    main()
