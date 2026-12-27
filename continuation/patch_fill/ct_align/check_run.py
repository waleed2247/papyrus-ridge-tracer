"""Recheck the trial against the frozen inputs, including a second run with hidden interiors."""
from pathlib import Path
import sys
import json
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from draw_new import hashfile
from predict_new import inputs,receipt
from refine import ct,predict,HERE,INSIDE


def check(run,cache):
    for line in (HERE/'PLAN.md').read_text().splitlines():
        if len(line)>66 and line[64:66]=='  ':
            h,name=line.split()
            path=HERE/name if name.endswith('.py') else run/name
            if name=='../review-seed':continue
            if hashfile(path)!=h:raise ValueError('digest differs for '+name)
    if receipt(run)!=json.loads((HERE/'receipt.json').read_text()):
        raise ValueError('run differs from frozen predictions')
    x,rows=inputs(run)
    a,b=[np.load(run/(k+'.npy'),allow_pickle=False) for k in ['base','aligned']]
    reports=json.loads((run/'diagnostics.json').read_text())
    def replay(i):
        sc=rows[i]['scroll']
        q=x[i].copy()
        q[INSIDE]=np.nan
        r,t,d=predict(q,sc,cache)
        if not np.array_equal(r,a[i]) or not np.array_equal(t,b[i]) or d!=reports[i]:
            raise ValueError('does not replay at '+str(i))
        if not np.array_equal(q[~INSIDE],t[~INSIDE]):
            raise ValueError('changed boundary')
        mu=np.linalg.norm(t.astype(float)-r,axis=-1)*ct.PITCH_UM[sc]
        if np.max(mu)>20.05:
            raise ValueError('shift cap exceeded beyond float32 tolerance')
        return np.max(mu)
    with ThreadPoolExecutor(max_workers=3) as pool:
        dist=list(pool.map(replay,range(len(rows))))
    print('exact replay and intact rims',len(rows),'max rounded shift (um)',max(dist))


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
