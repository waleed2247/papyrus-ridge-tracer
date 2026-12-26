"""Run the existing two CT trackers from a checked 320 by 40 PHerc. 139 band."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[1])]
import edge
from fetch_edges import retrieve
from transport import solve


def forecasts(band,cache,pins=None):
    b=np.asarray(band,dtype=float)
    if b.shape!=(320,40,3) or not np.isfinite(b).all() or not (b>0).all():
        raise ValueError('expected checked 320 by 40 vertices')
    ct,lo,factor=edge.volume(cache,b,pins)
    f,_,n=edge.frame(b)
    fields=edge.tensors(ct,f,n)
    wide,ok=edge.march(b,320,fields,lo,factor,f,n)
    del fields
    def grid(p,valid):
        return np.concatenate([b,np.where(valid[...,None],p,-1.)],axis=1).astype('<f4')
    return grid(wide[3],ok[3]),grid(*solve(b,ct,lo,factor))


def run(work,offline):
    from new_grow import inventory,arrays_sha
    records=inventory(work)
    pins=json.loads((HERE/'new-ct.json').read_bytes())
    cache=work/'ct'
    cache.mkdir(exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda k: retrieve(k,pins[k],cache,offline),sorted(pins)))
    out=work/'forecasts'
    out.mkdir()
    for letter,record in records.items():
        case=work/'cases'/record['case']
        b,_,_=edge.approved(case)
        if arrays_sha(b.astype('<f4'))!=record['seed_sha256']:
            raise ValueError('changed seed')
        w,t=forecasts(b,cache,pins)
        np.savez_compressed(out/(letter+'.npz'),wide=w,transport=t)
        print(letter,'valid CT targets',*[int((x[:,40:]>0).all(-1).sum()) for x in (w,t)],flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('--offline',action='store_true')
    args=parser.parse_args()
    run(args.work,args.offline)
