"""Verify OneSheet's 2d9185ad vertex return against the 52 PHerc0139 handoff grids."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
import tifffile

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import track_overlay as overlay

PINS = {'track_votes.csv':'bef676f68f56d4af78387ecafdc6336bb58a78f849a458ac87656671cd0c0aa6',
        'regions.csv':'2e1f54f2ce0c3d95480a847c9a7bb3fc0a1c985902912dbdec97bc9b7bd09731'}


def pinned(path):
    raw=path.read_bytes().replace(b'\r\n',b'\n')
    if sha256(raw).hexdigest()!=PINS[path.name]:
        raise ValueError('Unexpected file '+str(path))
    return raw


def check(grids,results,out):
    root=results/'extension-changed'
    keys=overlay.labels(results/'extension-changed.csv')
    votes=pinned(root/'track_votes.csv')
    summaries=pinned(root/'regions.csv')
    raw=csv.reader(votes.decode().splitlines())
    if next(raw)!=overlay.FIELDS:
        raise ValueError('Wrong vote columns')
    rows=[]
    by_patch=defaultdict(list)
    for patch,i,j,state,v,m in raw:
        item=(patch,int(i),int(j),state,int(v) if v else '',int(m) if m else '')
        by_patch[patch].append(item)
        rows.append(item)
    if len(rows)!=18960 or len(keys)!=52 or by_patch.keys()!=keys.keys():
        raise ValueError('Unexpected patch or vertex count')
    for window in overlay.PINS:
        src=grids/window
        for prior in overlay.inputs(src,root/window/'linked/patches.csv'):
            p=prior['patch']
            items=by_patch[p]
            grid=np.stack([tifffile.imread(src/'patches'/p/(k+'.tif')) for k in 'xyz'],-1)
            if (keys[p]['window']!=window or
                    not np.array_equal(np.argwhere((grid>0).all(-1)),[r[1:3] for r in items])):
                raise ValueError('Different sampled grid '+p)
            all_sites,_,_=overlay.regions(items,keys[p])
            win=all_sites['winding']
            expected=(int(prior['winding']),int(prior['seen']),float(prior['agree']),int(prior['used']))
            seen=all_sites['seen']
            actual=(win or 0,seen,np.round(all_sites['top']/seen,4) if seen else 0.,all_sites['used'])
            if expected!=actual:
                raise ValueError('Different whole-patch summary '+p)
            for _,_,_,state,v,m in items:
                ok=state in ('outside','miss') if v=='' else state==('agree' if v==win else 'dissent')
                if not ok or m!=win:
                    raise ValueError('Vote state or majority mismatch '+p)
    overlay.write_outputs(rows,keys,out)
    if (out/'regions.csv').read_bytes()!=summaries or (out/'track_votes.csv').read_bytes()!=votes:
        raise ValueError('Reconstructed results changed')
    with (out/'regions.csv').open() as f:
        regions={(r['patch'],r['region']):r for r in csv.DictReader(f)}
    with Path(overlay.__file__).with_name('track_support.csv').open() as f:
        prior={r['patch']:r for r in csv.DictReader(f)}
    if keys.keys()!=prior.keys():
        raise ValueError('Missing original screen')
    for group in ('0','1'):
        totals=defaultdict(lambda:[0,0])
        for p,r in keys.items():
            if r['control']!=group:
                continue
            growth,seed=(regions[p,k] for k in ('growth','seed'))
            n=int(growth['seen'])
            triggers=dict(sparse=int(growth['sparse']),few=n<30,
                          disagreement=0<n and 20*int(growth['top'])<19*n,
                          changed=growth['used']==seed['used']=='1' and growth['winding']!=seed['winding'])
            if any(prior[p][col]!=r[other] for col,other in
                    [('selected','control'),('failed','failed'),('case','case'),('mode','mode')]):
                raise ValueError('Patch metadata changed')
            start=int(prior[p]['review'])
            for k,value in dict(**triggers,any_growth=any(triggers.values()),base=start,
                                extended=start or any(triggers.values()),total=1).items():
                totals[k][1-int(r['failed'])]+=int(value)
        print('controls' if int(group) else 'changed',dict(totals))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('grids','results','out'):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    check(a.grids,a.results,a.out)
