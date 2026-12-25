"""Reference-free area fractions and maps on the requested grid."""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image

PITCH_MM=0.04746
PALETTE=np.array([[36,47,62],[227,231,234],[108,197,190],[12,95,102]],dtype='u1')


def load(path):
    with np.load(path,allow_pickle=False) as m:
        v,p,l,s,u=(m[k] for k in ('valid','presence','local2','seed2','usable'))
        if (v.ndim!=2 or v.shape[0]!=v.shape[1] or min(v.shape)<1 or
                any(a.shape!=v.shape for a in (p,l,s,u)) or
                any(a.dtype!=bool for a in (v,p,u)) or np.any(p&~v) or
                not ((s>=l)&(l>=0)).all() or np.isfinite(l[~v]).any() or np.any(u&~v)):
            raise ValueError(f'inconsistent map {path}')
        return v,p,l,s,u,str(m['geometry_sha256'].item())


def category(v,l,s,radius=6):
    return v.astype('u1')+(l<=radius**2).astype('u1')+(s<=radius**2).astype('u1')


def card(path,out=None):
    v,p,l,s,u,h=load(path)
    at6=l<=36
    if out is not None:
        Image.fromarray(PALETTE[category(v,l,s)]).save(out/(path.stem+'.png'))
    return dict(case=path.stem,size=len(v),requested=v.size,valid=int(v.sum()),
                usable=int(u.sum()),presence=int(p.sum()),local3=int((l<=9).sum()),
                local6=int(at6.sum()),local9=int((l<=81).sum()),seed6=int((s<=36).sum()),
                area_mm2=round(v.size*PITCH_MM**2,6),local_mm2=round(int(at6.sum())*PITCH_MM**2,6),
                local_percent=round(100*at6.mean(),4),seed_percent=round(100*(s<=36).mean(),4),
                local_pct_valid=round(100*at6[v].mean(),4) if v.any() else '',
                local_pct_skip_first=round(100*at6[:,1:].mean(),4),
                seed_pct_skip_first=round(100*(s[:,1:]<=36).mean(),4),geometry_sha256=h)


def save(rows,path):
    if not rows:
        raise ValueError('no maps')
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('maps',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    rows=[card(path,a.out) for path in sorted(a.maps.glob('*.npz'))]
    save(rows,a.out/'coverage.csv')
