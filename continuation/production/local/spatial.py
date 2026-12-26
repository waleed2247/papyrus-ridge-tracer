"""Check approximate CT exposure of new seed and target vertices against older geometry."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree


def cells(path):
    with np.load(path/'arrays.npz',allow_pickle=False) as a:
        return a['P'][a['K']],a['P'][a['S']]


def compare(old,new):
    prior=sorted(old.glob('*__07_extend_side_k40_s320__L*'))
    current=sorted(new.glob('*__07_extend_side_k40_s320__?'))
    if len(prior)!=5 or len(current)!=3:
        raise ValueError('expected A–E and F–H')
    for candidate in current:
        seed,growth=cells(candidate)
        positions=np.vstack((seed,growth))
        for other in prior+[p for p in current if p<candidate]:
            oldseed,oldgrowth=cells(other)
            d=cKDTree(np.vstack((oldseed,oldgrowth))).query(positions,distance_upper_bound=39.)[0]
            yield dict(candidate=candidate.name,other=other.name,
                minimum_under_39_vox=round(float(d.min()),3) if np.isfinite(d).any() else '',
                seed_within_13=int((d[:len(seed)]<13).sum()),
                growth_within_13=int((d[len(seed):]<13).sum()),
                total_within_39=int((d<39).sum()))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('old',type=Path)
    parser.add_argument('new',type=Path)
    args=parser.parse_args()
    rows=list(compare(args.old,args.new))
    sink=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
    sink.writeheader()
    sink.writerows(rows)
