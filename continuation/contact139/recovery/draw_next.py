"""Second registered cohort. Retain the first 20 exclusions and verify the original draw."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree

from fibres import check, load_lines
from catalog import catalog, choose
from contact_ct import box, starts
from fit import DATA


def interpolate(p, s, positions):
    return np.stack([np.interp(positions, s, axis) for axis in p.T], axis=-1)


def draw(db, affine, places, development, dest):
    check(development, DATA)
    old = starts(development)
    g = catalog(places, '0139')
    previous = choose(g, '0139')
    blocked = list(old)+[g[i][0] for i in previous]
    claim = sorted(i for i in g if i not in previous and np.linalg.norm(g[i][1]-g[i][2])>=8)
    marks = np.vstack([g[i][1:] for i in claim])
    tree = cKDTree(marks)
    prior = cKDTree(old)
    counts = Counter()
    candidates = []
    for uid, xyz in load_lines(db, affine):
        counts['read'] += 1
        length = np.linalg.norm(np.diff(xyz, axis=0), axis=1)
        if length.max()>20:
            counts['step'] += 1
            continue
        keep = np.r_[True, length>0]
        p = xyz[keep]
        s = np.r_[0., np.cumsum(length)][keep]
        if s[-1]<240:
            counts['short'] += 1
            continue
        u = np.arange(0, s[-1]+1.e-10)
        grid = interpolate(p,s,u)
        near = False
        for j0 in prior.query_ball_point((p.min(0)+p.max(0))/2, np.linalg.norm(np.ptp(p,axis=0))/2+10):
            v = np.diff(p, axis=0)
            x = old[j0]-p[:-1]
            t = np.clip((x*v).sum(1)/(v*v).sum(1), 0, 1)
            if np.linalg.norm(x-t[:,None]*v,axis=1).min() <= 10:
                near = True
                break
        if near:
            counts['near_dev'] += 1
            continue
        d, ids = tree.query(grid, k=2, distance_upper_bound=24.00000001)
        j = int(d[:,0].argmin())
        dist = d[j,0]
        if dist > 24:
            counts['far'] += 1
            continue
        match = tree.query_ball_point(grid[j], dist+1.e-10)
        place = min((np.linalg.norm(grid[j]-marks[k]), claim[k//2]) for k in match)[1]
        trials = []
        for sign in (1,-1):
            a, b = u[j]-110*sign, u[j]+130*sign
            if min(a,b)<0 or max(a,b)>s[-1]:
                continue
            start, end = interpolate(p,s,[a,b])
            mids = p[(s>min(a,b)) & (s<max(a,b))][::sign]
            trials.append((np.linalg.norm(start-g[place][0]), -sign, np.vstack((start,mids,end))))
        if not trials:
            counts['ends'] += 1
            continue
        line = min(trials, key=lambda t:t[:2])[2]
        seed = np.rint(line[0]).astype(int)
        try:
            box(seed,0)
            box(seed,1)
        except ValueError:
            counts['bounds'] += 1
            continue
        key = sha256(f'recover-v1/{place}/{uid}'.encode()).digest()
        band = 6 if dist<=6 else (12 if dist<=12 else 24)
        candidates.append((band,key,place,seed,line,float(dist)))
    counts['candidate_lines'] = len(candidates)
    chosen = set()
    rows = []
    lines = {}
    audit = []
    for band,key,place,seed,line,d in sorted(candidates, key=lambda r:r[:2]):
        if place in chosen or np.linalg.norm(seed-np.array(blocked),axis=1).min()<700:
            continue
        chosen.add(place)
        blocked.append(seed)
        nr = len(rows)+1
        rows.append([nr,*seed])
        lines[str(nr)] = line
        audit.append(dict(nr=nr,key=key.hex(),band=band,dist=d,place=place))
        if nr==40:
            break
    # Confirm the original draw before issuing the next cases.
    import io
    prior = json.loads(Path(__file__).with_name('draw.json').read_text())
    f = io.StringIO()
    w = csv.writer(f,lineterminator='\n')
    w.writerow(['nr','x','y','z'])
    w.writerows(rows[:20])
    if sha256(f.getvalue().encode()).hexdigest()!=prior['starts']:
        raise ValueError('Changed original start list')
    if sha256(b''.join(lines[str(i)].astype('<f8').tobytes() for i in range(1,21))).hexdigest()!=prior['ordered_paths']:
        raise ValueError('Changed first twenty walks')
    rows = [[i,*r[1:]] for i,r in enumerate(rows[20:],1)]
    lines = {str(i):lines[str(i+20)] for i in range(1,len(rows)+1)}
    audit = [dict(r,nr=i) for i,r in enumerate(audit[20:],1)]
    dest.mkdir()
    with (dest/'starts.csv').open('x',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['nr','x','y','z'])
        writer.writerows(rows)
    np.savez(dest/'test.npz', **lines)
    def digest(file):
        return sha256((dest/file).read_bytes()).hexdigest()
    summary = dict(counts=dict(counts), n=len(rows), starts=digest('starts.csv'),
                   paths=digest('test.npz'), ordered_paths=sha256(b''.join(
                       v.astype('<f8').tobytes() for v in lines.values())).hexdigest(),
                   bands=dict(Counter(r['band'] for r in audit)))
    (dest/'private.json').write_text(json.dumps(audit, indent=2))
    (dest/'receipt.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('db','affine','places','development','out'):
        cli.add_argument(arg,type=Path)
    a = cli.parse_args()
    draw(a.db, a.affine, a.places, a.development, a.out)
