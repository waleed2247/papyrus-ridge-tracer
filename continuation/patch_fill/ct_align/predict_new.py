"""Predict and record a receipt. No reference file read here."""
import csv
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import numpy as np
from draw_new import hashfile,SCROLLS,N
from refine import predict, INSIDE

FILES=['locations.csv','masked.npy','base.npy','aligned.npy','diagnostics.json']


def receipt(out):
    return {f:hashfile(out/f) for f in FILES}


def inputs(out):
    with (out/'locations.csv').open() as f:
        rows=list(csv.DictReader(f))
    a=np.load(out/'masked.npy',allow_pickle=False)
    if (a.shape!=(N*2,11,11,3) or len(rows)!=len(a) or not (a[:,INSIDE]==-1).all()
        or any(int(r['id'])!=i or r['scroll']!=SCROLLS[i//N] for i,r in enumerate(rows))):
        raise ValueError('invalid draw')
    return a,rows


def fit(out,cache,workers):
    if (out/'receipt.json').exists():raise ValueError('use a new draw directory')
    a,rows=inputs(out)
    def one(i):
        return predict(a[i],rows[i]['scroll'],cache)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results=[]
        for r in pool.map(one,range(len(rows))):
            results.append(r)
            if len(results)%4==0:print(len(results),'of',len(rows),flush=True)
    base,moved,meta=zip(*results)
    np.save(out/'base.npy',np.stack(base))
    np.save(out/'aligned.npy',np.stack(moved))
    (out/'diagnostics.json').write_text(json.dumps(meta,sort_keys=True,allow_nan=False,indent=1)+'\n')
    (out/'receipt.json').write_text(json.dumps(receipt(out),indent=2)+'\n')


if __name__=='__main__':
    fit(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
