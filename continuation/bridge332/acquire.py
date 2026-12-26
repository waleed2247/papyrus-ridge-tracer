"""Fetch only pinned evaluation inputs. Keep source annotations local."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys
import time

import requests

INDEX=Path(__file__).with_name('files.txt')
BASE='https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/slice_lines/PHerc0332_vcslices.volpkg.json/'

def sources(folder):
    for line in INDEX.read_text().splitlines():
        digest,name=line.split()
        yield folder/name,digest

def fetch(item):
    path,digest=item
    if not path.exists():
        for i in range(4):
            try:
                r=requests.get(BASE+path.name,timeout=50)
                r.raise_for_status()
                if sha256(r.content).hexdigest()!=digest:
                    raise ValueError('unexpected annotation')
                path.write_bytes(r.content)
                break
            except requests.RequestException:
                if i==3:
                    raise
                time.sleep(2**i)
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(path)

if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(6) as pool:
        print(len(list(pool.map(fetch,sources(folder)))),'verified files')
