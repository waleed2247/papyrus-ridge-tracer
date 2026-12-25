"""Compare successive 40-cell strips inside the same five long extensions."""
from pathlib import Path
import argparse
import csv
import numpy as np
from turn_check import verify, cases, status, match, winding


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('cases','turns','pred','out'):
        parser.add_argument(arg,type=Path)
    a=parser.parse_args()
    verify(a.turns)
    names,ids,p,q,v=cases(a.cases,a.pred)
    select=np.flatnonzero(np.bincount(ids)==320**2)
    if len(select)!=5:
        raise ValueError('Missing 320-cell extension')
    keep=np.isin(ids,select)
    ids,p,q,v=ids[keep],p[keep],q[keep],v[keep]
    centre=np.loadtxt(a.turns/'centre.csv',delimiter=',',skiprows=1).T
    ref=match(p,a.turns)
    other=np.zeros_like(ref)
    other[v]=match(q[v],a.turns)
    confident=status(ref)==0
    both=confident & v & (status(other)==0)
    same=both & (abs(winding(ref[:,0],centre)-winding(other[:,0],centre))<0.5)
    rows=[]
    for idx in select:
        with np.load(a.cases/names[idx]/'arrays.npz',allow_pickle=False) as case:
            y,x=np.where(case['S'])
            if not (np.ptp(y)==np.ptp(x)==319 and len(x)==320**2
                    and np.all(case['K'][np.unique(y),x.min()-1])):
                raise ValueError('Expected rightward growth')
        masks=[m[ids==idx] for m in (confident,same,both&~same,confident&~both,~v)]
        for j in range(8):
            part=(x-x.min())//40==j
            counts=[int(m[part].sum()) for m in masks]
            rows.append(dict(case=names[idx],start=j*40+1,end=(j+1)*40,sites=int(part.sum()),
                             clear=counts[0],same=counts[1],different=counts[2],
                             unresolved=counts[3],missing_all=counts[4]))
    with a.out.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    main()
