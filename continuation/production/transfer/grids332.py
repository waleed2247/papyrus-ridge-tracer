"""Verify or fetch the bounded official normal-grid subset for the fixed 53 cases."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import time
from urllib.request import urlopen

BASE = ('https://vesuvius-challenge-open-data.s3.amazonaws.com/'
        'PHerc0332/representations/predictions/surfaces/'
        '20251211183505-surface-20260413222639-surface-m7-L2-th0.2.normal-grids/')
META = 'bd8ac60ca7c6900a1a332f40777a3620d5a7af676554ce8874aae1c90eabe0da'
ATLAS = [('yz',750,2930),('xz',850,2100),('xy',4800,6280)]
ALL = [('yz',745,3310),('xz',795,2770),('xy',4150,6800)]
PINS = {4910:'b09e51a57713dd8cecb58f39657f033e6d503496edfa3956063eb61880610177',
        7190:'b62ff4d2077e402443990d3d3bafdc96d703efefe1612e63f0a5bd982539b516'}


def stage(path, download=False, jobs=6, atlas=False):
    keys=[f'{axis}/{i:06}.grid' for axis,lo,hi in (ATLAS if atlas else ALL)
          for i in range(lo,hi)]

    def load(key):
        file=path/key
        if not file.exists() and download:
            file.parent.mkdir(parents=True,exist_ok=True)
            for i in range(5):
                try:
                    with urlopen(BASE+key,timeout=60) as r:
                        raw=r.read(8_000_000)
                        if r.status!=200 or len(raw)==8_000_000:
                            raise OSError('expected a complete grid response')
                    break
                except OSError:
                    if i==4:
                        raise
                    time.sleep(2**i)
            if key!='metadata.json' and raw and raw[:4]!=b'VCGS':
                raise ValueError('unexpected response '+key)
            with file.open('xb') as f:
                f.write(raw)
        raw=file.read_bytes()
        return sha256(raw).hexdigest(),len(raw)

    if load('metadata.json')[0]!=META:
        raise ValueError('normal grid metadata changed')
    accumulator=sha256()
    total=0
    with ThreadPoolExecutor(jobs) as pool:
        for key,(digest,size) in zip(keys,pool.map(load,keys),strict=True):
            total+=size
            accumulator.update((key+' '+digest+'\n').encode())
    if accumulator.hexdigest()!=PINS[len(keys)]:
        raise ValueError('grid inventory mismatch, verify the cache against the source')
    print('Verified',len(keys),'grids,',total,'bytes')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('path',type=Path)
    cli.add_argument('--download',action='store_true')
    cli.add_argument('--jobs',type=int,default=6)
    cli.add_argument('--atlas-only',action='store_true')
    args=cli.parse_args()
    stage(args.path,args.download,args.jobs,args.atlas_only)
