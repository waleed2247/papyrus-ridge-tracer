"""Paired local perturbation test on one previously viewed VOLUTA surface."""
import argparse
import csv
from dataclasses import replace
from pathlib import Path
import sys

import numpy as np
from . import review, isolated
from .loader import verified
from .core import digest


def centres(mask, exclusion):
    # An integral image gives the number of valid points per candidate square.
    s = np.pad(mask.astype(int), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    full = s[11:,11:] - s[:-11,11:] - s[11:,:-11] + s[:-11,:-11]
    r, c = np.where(full == 121)
    r += 5
    c += 5
    height, width = mask.shape
    for i in range(4):
        a,b = i*height//4, (i+1)*height//4
        for j in range(6):
            x,y = j*width//6, (j+1)*width//6
            fit = (r >= a+5) & (r < b-5) & (c >= x+5) & (c < y-5)
            idx = np.flatnonzero(fit & ((abs(r-exclusion[0]) > 20) | (abs(c-exclusion[1]) > 20)))
            centre = None
            if idx.size:
                k = idx[np.argmin((2*r[idx]-a-b+1)**2 + (2*c[idx]-x-y+1)**2)]
                centre = int(r[k]), int(c[k])
            yield i*6+j, centre


def run(turns, local=False):
    n,name,scan,exclusion,pitch = ((64,'PHerc0139','20250728140407',(85,477),9.362)
        if local else (36,'PHerc1667','20251217075048',(304,190),2.399))
    target, inside, outside = [verified(turns / f'{name}_t{k:03}') for k in (n,n-1,n+1)]
    if target.scan != scan or target.turn != n:
        raise ValueError('Wrong VOLUTA development mesh')
    state = digest(target.xyz)
    r,c = np.indices((11,11)) - 5
    count = 0
    for band, centre in centres(target.trusted,exclusion):
        if centre is None:
            yield dict(band=band, kind='empty')
            continue
        i,j = centre
        truth = target.xyz[i-5:i+6,j-5:j+6].copy()
        normal = np.cross(truth[5,6]-truth[5,4], truth[6,5]-truth[4,5]).astype(float)
        if np.linalg.norm(normal) == 0:
            raise ValueError('Undefined normal')
        normal *= (-1)**count * 45 / (np.linalg.norm(normal)*pitch)
        count += 1
        inside7 = np.maximum(abs(r),abs(c)) <= 3
        for kind, w in [('original',np.zeros_like(r)),('point',(r==0)&(c==0)),
                        ('smooth',np.exp(-(r*r+c*c)/4.5)*inside7)]:
            obs = (truth+w[...,None]*normal).astype('f4')
            masks = dict(valid=np.ones((11,11),bool), trusted=np.ones((11,11),bool),
                         protected=np.zeros((11,11),bool))
            trial = replace(target, xyz=obs, hashes={}, **masks)
            v = (isolated(trial,inside,outside,(5,5),isolated_site=True) if local
                 else review(trial,inside,outside,(5,5)))
            def peak(x):
                if x.shape == (3,3,3):
                    y = obs.copy()
                    y[4:7,4:7] = x
                    x = y
                return round(float(np.linalg.norm(x.astype(float)-truth,axis=-1).max()*pitch),4)
            row = dict(band=band, row=i, column=j, kind=kind,
                       decision=v.report['decision'], selected=v.report['selection'],
                       initial=peak(obs), policy=peak(v.selected_copy()),
                       reasons=' '.join(v.report['reasons']))
            row.update({k:peak(a) for k,a in v.previews.items()})
            yield row
    if digest(target.xyz) != state:
        raise RuntimeError('Source changed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('turns',type=Path)
    parser.add_argument('--isolated',action='store_true',help='Separate VOLUTA 139 point test')
    args = parser.parse_args()
    writer = csv.DictWriter(sys.stdout, fieldnames='band row column kind decision selected initial policy bend ridge point reasons'.split(),lineterminator='\n')
    writer.writeheader()
    writer.writerows(run(args.turns, args.isolated))
