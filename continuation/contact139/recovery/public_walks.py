"""Recover the two registered test samples using only public inputs.

This verifies the selected walks, not the private development exclusions.
No original contacts, private paths, or annotation identities are distributed.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from catalog import catalog, choose
from draw import interpolate
from fibres import load_lines
from make_guide import guides


def key(x):
    return sha256(np.asarray(x,dtype='<f8').tobytes()).hexdigest()


def rebuild(db, transform, places, out):
    here = Path(__file__).parent
    wanted = json.loads((here/'walk_hashes.json').read_text())
    todo = set(wanted['draw']+wanted['second'])
    if len(todo)!=40:
        raise ValueError('Expected 40 different paths')
    found = {}
    g = catalog(places, '0139')
    omit = set(choose(g,'0139'))
    marks = np.vstack([row[1:] for i,row in sorted(g.items()) if i not in omit
                       and np.linalg.norm(row[1]-row[2])>=8])
    tree = cKDTree(marks)
    for _, xyz in load_lines(db, transform):
        lengths = np.linalg.norm(np.diff(xyz,axis=0),axis=1)
        if lengths.max()>20:
            continue
        keep = np.r_[True,lengths>0]
        s = np.r_[0.,np.cumsum(lengths)][keep]
        p = xyz[keep]
        if s[-1]<240:
            continue
        u = np.arange(0,s[-1]+1.e-10)
        distances = tree.query(interpolate(p,s,u),distance_upper_bound=24.00000001)[0]
        j = int(np.argmin(distances))
        if distances[j]>24:
            continue
        for direction in (1,-1):
            a,b = j-direction*110, j+direction*130
            if min(a,b)<0 or max(a,b)>s[-1]:
                continue
            endpoints = interpolate(p,s,[a,b])
            middle = p[(s>min(a,b)) & (s<max(a,b))][::direction]
            line = np.vstack([endpoints[0],middle,endpoints[1]])
            h = key(line)
            if h in todo:
                found[h] = line
    if set(found)!=todo:
        raise ValueError(f'Only {len(found)} of {len(todo)} matched. Check input versions.')
    out.mkdir()
    for name,keys in wanted.items():
        folder = out/name
        folder.mkdir()
        info = json.loads((here/(name+'.json')).read_text())
        lines = {str(i):found[h] for i,h in enumerate(keys,1)}
        if sha256(b''.join(v.astype('<f8').tobytes() for v in lines.values())).hexdigest()!=info['ordered_paths']:
            raise ValueError('Walk order changed')
        np.savez(folder/'test.npz', **lines)
        with (folder/'starts.csv').open('x',newline='') as f:
            w = csv.writer(f,lineterminator='\n')
            w.writerow(['nr','x','y','z'])
            w.writerows([[i,*np.rint(q[0]).astype(int)] for i,q in lines.items()])
        if sha256((folder/'starts.csv').read_bytes()).hexdigest()!=info['starts']:
            raise ValueError('Start lock mismatch')
        if name=='second':
            guides(folder/'test.npz',folder/'guide.csv')
            if sha256((folder/'guide.csv').read_bytes()).hexdigest()!=info['guide_sha256']:
                raise ValueError('Guide lock mismatch')
        print(name, len(lines), 'public walks verified')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ['db','transform','places','out']:
        cli.add_argument(k,type=Path)
    rebuild(**vars(cli.parse_args()))
