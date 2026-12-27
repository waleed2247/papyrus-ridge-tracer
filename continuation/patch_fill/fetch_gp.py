"""Acquire only the ten original 20230205180739 TIFXYZ meshes (37.52 MiB)."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from time import sleep
from urllib.request import urlopen
import sys

from read_gp import SITES

BASE='https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/segments/'

def fetch(root,manifest):
    root=Path(root)
    expected={k:h for h,k in (line.split() for line in Path(manifest).read_text().splitlines())}
    keys=[f'{s}/{name}' for s in SITES for name in ('meta.json','x.tif','y.tif','z.tif')]
    if set(keys)!=set(expected):
        raise ValueError('incomplete or unexpected mesh manifest')
    def one(key):
        sid,name=key.split('/')
        dst=root/key
        dst.parent.mkdir(exist_ok=True,parents=True)
        url=f'{BASE}{sid}/mesh/{sid}-on-20230205180739-7.91um.tifxyz/{name}'
        if dst.exists():
            if sha256(dst.read_bytes()).hexdigest()!=expected[key]:
                raise ValueError('cached mesh mismatch '+key)
            return
        for wait in (0,1,4):
            try:
                sleep(wait)
                with urlopen(url,timeout=60) as r:
                    data=r.read()
                break
            except OSError:
                if wait==4:
                    raise
        if sha256(data).hexdigest()!=expected[key]:
            raise ValueError('public mesh changed '+key)
        tmp=dst.with_suffix('.part')
        tmp.write_bytes(data)
        tmp.replace(dst)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(one,keys))

if __name__=='__main__':
    fetch(*map(Path,sys.argv[1:]))
