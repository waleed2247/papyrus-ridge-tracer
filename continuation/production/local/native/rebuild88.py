"""Rebuild three public graph subsets from their manifest and verified source arrays."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import numpy as np
import tifffile

from confirm import GROUPS, inventory, reference
import csv
from rebuild332 import check, sample

HERE=Path(__file__).resolve().parent
EXT=HERE.parents[2]/'fibers/coverage/rescue/external'
sys.path[:0]=[str(HERE.parents[2]),str(EXT)]
import graph332


def rebuild(work,cache,offline):
    def read(key,digest,path):
        if not offline:
            graph332.get(path,graph332.BASE+key,digest)
        return check(path,digest)
    meta=read('INVENTORY.json',graph332.INVENTORY,cache/'raw_INVENTORY.json')
    pins={e['path']:e['sha256'] for e in json.loads(meta)['entries']}
    manifests={}
    for group,name in zip(('g','n','l'),('graph5500','next5500','next4500')):
        manifests[group]=check(EXT/(name+'.csv'),GROUPS[group][1])
        if (work/group).exists():
            raise FileExistsError('use fresh g,n,l directories')
    static=np.tile(np.arange(80)<40,(40,1))
    def one(row):
        path=cache/'graph'/row['source']
        for key in 'xyz':
            file=key+'.tif'
            src=graph332.PREFIX+row['source']+'/'+file
            read(src,pins[src],path/file)
        q=np.stack([tifffile.imread(path/(key+'.tif')) for key in 'xyz'],-1)
        p=sample(q,dict(row,reverse=0))
        d=dest/row['case']
        d.mkdir()
        np.savez(d/'arrays.npz',P=p,K=static,S=~static,V=np.ones_like(static))
    for group,raw in manifests.items():
        dest=work/group
        dest.mkdir(parents=True)
        rows=list(csv.DictReader(raw.decode().splitlines()))
        def group_by_source(seq):
            for row in seq:
                one(row)
        # Some inputs have two windows. Fetch once per source, serially within it.
        with ThreadPoolExecutor(4) as pool:
            sources=sorted({r['source'] for r in rows})
            list(pool.map(group_by_source,[[r for r in rows if r['source']==s] for s in sources]))
        (dest/'manifest.csv').write_bytes(raw)
    for item in inventory(work):
        reference(work,item)
    print('Verified all 88 reference hashes.')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path)
    cli.add_argument('cache',type=Path)
    cli.add_argument('--offline',action='store_true')
    rebuild(**vars(cli.parse_args()))
