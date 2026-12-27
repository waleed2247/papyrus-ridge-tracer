"""Get the exact public reference meshes without annotations, scans or title data."""
import hashlib
from pathlib import Path
from urllib.request import urlopen
import sys

import fetch_gp
from read1667 import DIGESTS

BASE=('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc1667/'
      'segments/20260612121456-w011_20260108140509268_merged_v4_flatboi_straightened_v4/'
      'mesh/20260612121456-on-20251217075048-2.399um-t2.tifxyz/')


def get(data):
    fetch_gp.fetch(data/'meshgp',Path(__file__).with_name('SHA256SUMS'))
    folder=data/'mesh1667'
    folder.mkdir(parents=True,exist_ok=True)
    for name,digest in DIGESTS.items():
        dst=folder/name
        if dst.exists():
            raw=dst.read_bytes()
        else:
            with urlopen(BASE+name,timeout=120) as f:
                raw=f.read()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError('changed public input '+name)
        if not dst.exists():
            dst.write_bytes(raw)


if __name__=='__main__':
    get(Path(sys.argv[1]))
