"""New mesh holdout for NEXT.md. No outcome data are required for exclusion."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import numpy as np
from scipy.spatial import cKDTree
from graph332 import candidates,sample,digest,save

HERE = Path(__file__).resolve().parent


def select(cache,out,previous,lower=False):
    used = []
    exclude = set()
    names = ['atlas4500.csv','atlas5500.csv','graph5500.csv']
    if lower:
        names.append('next5500.csv')
    for folder,manifest in zip(previous,names,strict=True):
        with (HERE/manifest).open() as f:
            for row in csv.DictReader(f):
                with np.load(folder/row['case']/'arrays.npz',allow_pickle=False) as file:
                    p = file['P'].astype('<f4')
                if digest(p.tobytes())!=row['digest']:
                    raise ValueError('Reference changed')
                used.append(p.reshape(-1,3))
                exclude.add(row["source"])
    if len(used)!=(66 if lower else 34):
        raise ValueError('Wrong exclusions')
    out.mkdir()
    rows = []
    tree = cKDTree(np.concatenate(used))
    z0 = 4500 if lower else 5500
    for source,grid in candidates(cache,0 if lower else 300,900,z0):
        if source in exclude:
            continue
        window = next(sample(grid,[],exclude=tree,z0=z0),None)
        if window is None:
            continue
        p,a,b,trans = window
        case = f'next_{z0}_{len(rows):03d}'
        dest = out/case
        dest.mkdir()
        k = np.zeros((40,80),bool)
        k[:,:40] = True
        np.savez(dest/'arrays.npz',P=p,K=k,S=~k,V=np.ones_like(k))
        rows.append(dict(case=case,source=source,transpose=trans,row=a,col=b,
                         zmin=float(p[...,2].min()),zmax=float(p[...,2].max()),digest=digest(p.tobytes())))
        if len(rows)==32:
            break
        used.append(p.reshape(-1,3))
        tree = cKDTree(np.concatenate(used))
    if len(set(r['source'] for r in rows))!=len(rows) or not rows:
        raise ValueError('Check eligible mesh list')
    save(out/'manifest.csv',rows)


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('cache','out','atlas45','atlas55','graph'):
        cli.add_argument(name,type=Path)
    cli.add_argument("--lower",type=Path,help="Directory holding the previous 32 reference cases")
    a = cli.parse_args()
    prev = [a.atlas45,a.atlas55,a.graph]
    select(a.cache,a.out,prev+([a.lower] if a.lower else []),bool(a.lower))
