"""Build just the frozen CT benchmark inputs, without a winding or cutter run."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from replay import EXT, inventory
from predict332 import fetch
import atlas332
import graph332
import next332


def prepare(w):
    w.mkdir(exist_ok=True,parents=True)
    atlas = w/'atlas.parquet'
    if not atlas.exists():
        atlas332.fetch_ranges(atlas)
    atlas332.build(atlas,w/'a55',5500,6500)
    atlas332.build(atlas,w/'a45',4500,5500)
    gc = w/'graph-cache'
    graph332.build(gc,w/'g')
    prev = [w/x for x in ('a45','a55','g')]
    next332.select(gc,w/'n',prev)
    next332.select(gc,w/'l',prev+[w/'n'],lower=True)
    pins = {}
    for _,_,tag,_ in inventory(w):
        for key,value in json.loads((EXT/('ct'+tag+'.json')).read_bytes()).items():
            if pins.setdefault(key,value)!=value:
                raise ValueError('inconsistent CT pin')
    (w/'ct').mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda k: fetch(k,w/'ct',pins), sorted(pins)))
    print('Verified all manifests and',len(pins)-1,'CT chunks')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    prepare(parser.parse_args().work.resolve())
