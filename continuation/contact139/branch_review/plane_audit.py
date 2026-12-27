"""Exploratory control. How often is the key sample off-plane even on correct calls?"""
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
import requests

from transfer import check, s, digest
from lock import verify
from score import read_key
from case081 import registered
import catalog


def offset(points, xyz):
    p = (2*points[0]+.5)[::-1]
    arc = np.r_[0,np.cumsum(np.linalg.norm(np.diff(xyz,axis=0),axis=1))]
    interp = lambda u: np.stack([np.interp(u,arc,v) for v in xyz.T],axis=-1)
    grid = np.arange(0,arc[-1],4.)
    hits = []
    for direction in (1,-1):
        start = grid-direction*110*9.362/2.399
        for i in np.flatnonzero(np.linalg.norm(interp(start)-p,axis=1)<.5):
            if 0 <= start[i] <= arc[-1]:
                hits.append((grid[i],start[i]))
    check(len(hits)==1,'ambiguous hand-fibre location')
    normal = s.frame(points)[1][2,::-1]
    where,start=hits[0]
    q=interp(where)
    return abs(float((q-p)@normal))*2.399, q, float(np.linalg.norm(interp(start)-p))


def audit(root,cache,draw):
    verify(root)
    cache.mkdir(exist_ok=True,parents=True)
    truth = read_key(root/'key.json')
    keys = json.loads((root/'key.json').read_text())
    marks = dict(s.rows(root/'hundred.csv'))
    with (root/'queue.csv').open() as f:
        calls = {r['id']:r for r in csv.DictReader(f)}
    def one(r):
        name = r['fibre']+'.json'
        file = cache/name
        for retry in range(4):
            try:
                if not file.exists():
                    res = requests.get('https://dl.ash2txt.org/other/annotators/0139_fibers/'+name,timeout=40)
                    res.raise_for_status()
                    check(len(res.json()['line_points']) >= 2,'empty fibre')
                    file.write_bytes(res.content)
                break
            except requests.RequestException:
                if retry==3:
                    raise
                time.sleep(1+retry)
        key = r['nr']
        xyz = np.array(json.loads(file.read_bytes())['line_points'])
        try:
            z, q, residual = offset(marks[key],xyz)
        except ValueError as e:
            raise ValueError('check fibre '+key) from e
        def match(k):
            a=calls[key][k]
            return 'open' if a=='none' else ('match' if a==truth[key] else 'miss')
        return q,residual,[key,hashlib.sha256(file.read_bytes()).hexdigest(),z,match('ct'),match('decision')]
    with ThreadPoolExecutor(max_workers=8) as pool:
        xyz,residuals,result=zip(*pool.map(one,keys))
    # Check the reconstructed sample independently in the registered frame.
    path=draw/'PHerc0139_all_places.csv'
    check(digest(path)==catalog.PINS['0139'],'wrong catalogue')
    with path.open() as f:
        coarse={(r['place'],r['mark']):np.array([float(r[k+'_9um']) for k in 'xyz'])
                for r in csv.DictReader(f)}
    flat_errors=[]
    for x,r in zip(registered(np.array(xyz),draw/'r2.json'),keys):
        m=coarse[r['place'],r['right']]
        other=coarse[r['place'],'Abd Elilah' if r['right']=='AndreasHad04' else 'AndreasHad04']
        n=(m-other)/np.linalg.norm(m-other)
        flat=np.linalg.norm(x-m-((x-m)@n)*n)
        flat_errors.append(abs(flat-r['along the sheet, voxels']))
        check(abs((x-m)@n)<=3 and abs((x-other)@n)>=7 and flat<=24,'wrong side '+r['nr'])
    print('max start residual and flat difference in their respective grids',max(residuals),max(flat_errors))
    check(max(flat_errors)<.1,'reconstructed offset discrepancy')
    with (cache/'offsets.csv').open('w',newline='') as f:
        table=csv.writer(f,lineterminator='\n')
        table.writerow(['id','sha256','normal_um','ridge','onesheet'])
        table.writerows(result)
    for i in (3,4):
        for group in ('match','miss','open'):
            a=np.array([r[2] for r in result if r[i]==group])
            print(i,group,len(a),int(sum(a>12*s.PITCH)),float(np.median(a)))
    print('081',next(r for r in result if r[0]=='081'))
    print(hashlib.sha256((cache/'offsets.csv').read_bytes()).hexdigest())


if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
