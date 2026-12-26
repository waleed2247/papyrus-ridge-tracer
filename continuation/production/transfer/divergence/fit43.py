"""Rebuild CT alternatives for the 43 graph cases from the transfer workspace."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]/'joint/effort'))
from policy import HERE as EFFORT, load
from fresh import prior_pins
from predict332 import fetch, edge
from fit import run


def prepare(work,offline):
    pins = prior_pins()
    manifest = EFFORT/'fresh.csv'
    if (work/'f/manifest.csv').read_bytes()!=manifest.read_bytes():
        raise ValueError('changed graph inventory')
    keys = {'1_.zarray'}
    for row in load(manifest):
        band,_,_ = edge.approved(work/'f'/row['case'])
        keys.update('1_'+'_'.join(map(str,p)) for p in edge.cover(*edge.bounds(band,1)))
    cache = work/'ct'
    if not keys.issubset(pins):
        raise ValueError('unexpected CT footprint')
    if offline and not all((cache/k).is_file() for k in keys):
        raise FileNotFoundError('missing CT cache')
    cache.mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda k:fetch(k,cache,pins),sorted(keys)))
    print('Checked',len(keys)-1,'CT chunks',flush=True)


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--offline',action='store_true')
    p.add_argument('--jobs',type=int,default=1)
    a = p.parse_args()
    prepare(a.work.resolve(),a.offline)
    run(a.work.resolve(),a.output.resolve(),a.jobs)
    if (a.output/'predictions.csv').read_bytes()!=(EFFORT/'fits43.csv').read_bytes():
        raise ValueError('changed CT predictions')
    print('Verified all 129 CT predictions.')
