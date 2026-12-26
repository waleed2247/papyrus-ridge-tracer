"""Exploratory intensity control on already scored manual A/B/C cases only.

For each exported centreline, compare the view supplied to the algorithm
sampled on that line and a chord at the same longitudinal stations. This
explains why a bright-looking path is insufficient for automatic acceptance.
No Sheetstack cases, preference CSVs or timed-study windows are used.
"""
import csv
from pathlib import Path
import argparse

import numpy as np
from scipy.ndimage import map_coordinates

from bench import lock
from bridge import frame, HALF

def intensity(view, pair, path):
    b,v,w=frame(pair)
    x=np.arange(0,len(b),2)
    h=(path-b[x])@v/4
    if not np.allclose(b[x]+h[:,None]*4*v,path,atol=.002,rtol=0):
        raise ValueError('path off grid')
    return float(np.mean(map_coordinates(view,[x,h+HALF],order=1)))

def calculate(pred,table):
    lock(pred,True)
    with table.open() as f:
        inputs=list(csv.DictReader(f))
    if len(inputs)!=153 or {r['site'] for r in inputs}!={f'L{i:02}{j}' for i in range(1,52) for j in 'ABC'}:
        raise ValueError('expected the whole A/B/C evaluation')
    rows=[]
    for r in inputs:
        k=r['site']
        with np.load(pred/(k+'.npz')) as buf:
            if int(buf['valid'])!=int(r['valid']):
                raise ValueError('different eligibility')
            if not buf['valid']:
                continue
            diff=intensity(buf['view'],buf['pair'],buf['bridge'])-intensity(buf['view'],buf['pair'],buf['line'])
            rows.append(dict(site=k,ct_minus_chord=round(diff,4),brighter=int(diff>0),
                             max_error_lower=int(float(r['bridge_max_um'])<float(r['line_max_um'])),
                             bridge_ok=r['bridge_ok'],line_ok=r['line_ok'],stable=r['stable']))
    return rows

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ['pred','table','output']:
        cli.add_argument(k,type=Path)
    a=cli.parse_args()
    rows=calculate(a.pred,a.table)
    with a.output.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for label,part in [('all',rows),('brighter',[r for r in rows if r['brighter']]),('stable',[r for r in rows if int(r['stable'])])]:
        print(label,len(part),{k:sum(int(row[k]) for row in part) for k in ('max_error_lower','bridge_ok','line_ok')})
