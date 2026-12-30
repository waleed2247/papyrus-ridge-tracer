"""Prespecified vertex-distance sensitivity, external to the patch decision method.

Run with Python, scipy, numpy and Pillow. Provide a local pinned checkout and
the VOLUTA history_pins.json. No network or mesh writes. The nearest valid
sample of each adjacent grid is used directly in Euclidean voxel coordinates.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import scipy
from PIL import Image
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree

PITCH = 9.362
RADIUS = 500.
NREF = 4000
SEED = 20261230
PIN = '6e15b439022713a8629c8861170540dab69c42a0'


def checked(root, pin, rel):
    b = (root / rel).read_bytes()
    expected = pin['blobs'][rel]
    h = hashlib.sha1(f'blob {len(b)}\0'.encode()+b, usedforsecurity=False)
    if len(b) != expected['size'] or h.hexdigest() != expected['sha']:
        raise ValueError(f'Input mismatch {rel}')
    return b


def grid(root, pin, turn):
    path = f'turns/PHerc0139_t{turn:03d}/'
    meta = json.loads(checked(root,pin,path+'meta.json'))
    if meta['volume']!='20250728140407' or meta['turn']!=turn or meta['voxel_um']!=PITCH:
        raise ValueError('Wrong scan')
    def plane(name):
        with Image.open(io.BytesIO(checked(root,pin,path+name+'.tif'))) as im:
            return np.array(im)
    xyz = np.stack([plane(i) for i in 'xyz'],axis=-1)
    valid = plane('mark')>0
    if not np.isfinite(xyz).all() or not np.array_equal(valid,(xyz>=0).all(-1)):
        raise ValueError('Unexpected validity masks')
    return xyz,valid


def score_maps(xyz, valid, inner, outer):
    points = xyz[valid]
    gaps = []
    for verts in [inner,outer]:
        kd = cKDTree(verts)
        d = kd.query(points, workers=1, distance_upper_bound=np.nextafter(RADIUS/PITCH,np.inf))[0]*PITCH
        d[d>RADIUS] = np.inf
        gaps.append(d)
    complete = np.isfinite(gaps[0]) & np.isfinite(gaps[1])
    signed = np.full(valid.shape,np.nan)
    tmp = np.full(len(points),np.nan)
    tmp[complete] = gaps[0][complete]-gaps[1][complete]
    signed[valid] = tmp
    difference = np.abs(np.diff(signed,axis=1))
    edge = np.where(np.isfinite(difference),difference,-np.inf)
    window = maximum_filter(edge,size=(5,7),mode='constant',cval=-np.inf)
    score = np.full(valid.shape,-np.inf)
    score[2:-2,3:-4] = window[2:-2,3:-3]
    score[~valid] = -np.inf
    return score,edge


def work(args):
    root,pin,turn,group=args
    xyz,valid=grid(root,pin,turn)
    def points(t):
        a,m=grid(root,pin,t)
        return a[m]
    score,edge=score_maps(xyz,valid,points(turn-1),points(turn+1))
    eligible=np.flatnonzero(np.isfinite(score))
    picks=np.random.default_rng([SEED,turn]).choice(eligible,NREF,replace=True)
    ref=score.ravel()[picks]
    control_hash=hashlib.sha256(picks.astype('<i8').tobytes()).hexdigest()
    scores_hash=hashlib.sha256(ref.astype('<f8').tobytes()).hexdigest()
    allscores=score.ravel()[eligible]
    rows=[]
    for rec,g in group:
        pin_xyz = np.array([float(g[k]) for k in 'xyz'])
        sq = ((xyz-pin_xyz)**2).sum(-1)
        sq[~valid]=np.inf
        r,c = map(int,np.unravel_index(sq.argmin(),sq.shape))
        v = score[r,c]
        crop = edge[r-2:r+3,c-3:c+4]
        row=dict(record=rec,turn=turn,kind=g['kind'],window=g['window'],marked=g['marked'],
                 row=r,column=c,distance_um=round(float(np.sqrt(sq[r,c])*PITCH),6),
                 eligible=len(eligible),finite_edges=int(np.isfinite(crop).sum()),score_um=None,
                 ge_4000=None,tail=None,top_11=None,full_tail=None,peak_row=None,peak_left_col=None,
                 controls_sha256=control_hash,scores_sha256=scores_hash)
        if np.isfinite(v):
            assert v==crop.max()
            a,b=np.unravel_index(crop.argmax(),crop.shape)
            count=int((ref>=v).sum())
            q=(count+1)/(NREF+1)
            row.update(score_um=float(v),ge_4000=count,tail=q,top_11=q<=.11,
                       full_tail=float((allscores>=v).mean()),peak_row=int(r-2+a),peak_left_col=int(c-3+b))
        rows.append(row)
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--pins',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,choices=(1,2),default=2)
    a=p.parse_args()
    pins=json.loads(a.pins.read_text())
    if pins['pin']!=PIN:
        raise ValueError('Expected pinned VOLUTA 1.2')
    raw=checked(a.cache,pins,'by_lot.csv')
    groups=defaultdict(list)
    for i,case in enumerate(csv.DictReader(io.StringIO(raw.decode())),1):
        if case['in_this_version']=='yes':
            groups[int(case['turn'][1:])].append((i,case))
    rows=[]
    with ProcessPoolExecutor(a.workers) as pp:
        for batch in pp.map(work,[(a.cache,pins,t,groups[t]) for t in sorted(groups)]):
            rows += batch
            print(batch[0]['turn'],len(rows),flush=True)
    rows.sort(key=lambda x:x['record'])
    vals=[r for r in rows if r['tail'] is not None]
    a.out.mkdir(parents=True,exist_ok=False)
    with (a.out/'vertex.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    summary=dict(pin=PIN,source_sha256=hashlib.sha256(raw).hexdigest(),nturns=len(groups),
                 ncases=len(rows),excluded=[r['record'] for r in rows if r['tail'] is None],
                 eligible=len(vals),pitch=PITCH,radius=RADIUS,seed=SEED,nref=NREF,
                 reference_ge='(1+count(ref>=observed))/4001',numpy=np.__version__,scipy=scipy.__version__)
    for key in ['tail','full_tail']:
        x=np.array([r[key] for r in vals])
        summary[key]=dict(median=float(np.median(x)),capture={str(t):int((x<=t).sum()) for t in [.01,.05,.10,.11,.2,.25,.5]},
                        records=[r['record'] for r in vals if r[key]<=.11])
    report=json.dumps(summary,indent=2)
    (a.out/'vertex-summary.json').write_text(report+'\n')
    print(report)

if __name__=='__main__':
    main()
