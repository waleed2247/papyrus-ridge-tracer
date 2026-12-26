"""Paired VOLUTA 1.0/1.1 check on the original public 1.9 mm case."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import time
from urllib.request import urlopen

import numpy as np
from scipy.spatial import cKDTree
import tifffile

import turn_check as tc

HERE = Path(__file__).resolve().parent
NAME = '0139_w059__04_extend_side_k40_s40__L0'
NEW = range(50,67)


def fetch(root, offline=False):
    pins = json.loads((HERE/'voluta_w059_pins.json').read_text())
    url = 'https://raw.githubusercontent.com/AndreasHad04/pherc139-unrolled/'+pins['commit']+'/'
    expected = {'centre.csv'} | {f'turns/PHerc0139_t{i:03d}/{k}.tif'
                                 for i in NEW for k in ('x','y','z','mark')}
    if set(pins['files']) != expected:
        raise ValueError('Unexpected turn manifest')

    def get(name):
        dst = root/name
        if dst.is_file() or offline:
            data = dst.read_bytes()
        else:
            for j in range(3):
                try:
                    with urlopen(url+name,timeout=60) as r:
                        data = r.read(8_000_000)
                    break
                except OSError:
                    if j==2:
                        raise
                    time.sleep(2**j)
        if hashlib.sha256(data).hexdigest() != pins['files'][name]:
            raise ValueError('Wrong VOLUTA file '+name)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open('xb') as f:
                f.write(data)

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(get, sorted(expected)))


def inputs(case, pred):
    with np.load(case,allow_pickle=False) as a:
        p,v,k,s = (a[t] for t in 'PVKS')
    h = hashlib.sha256()
    for arr in (p,v,k,s):
        h.update(np.ascontiguousarray(arr).tobytes())
    if h.hexdigest()!=json.loads((HERE/'benchmark_pins.json').read_text())['cases'][NAME]:
        raise ValueError('Unexpected target')
    with np.load(pred,allow_pickle=False) as a:
        q,ok = a['Q'],a['VQ']
    if (q.shape!=p.shape or ok.dtype!=bool or not np.array_equal(ok,k|s) or not np.array_equal(q[k],p[k])
            or not np.isfinite(q[ok]).all() or (q[ok]<=0).any()):
        raise ValueError('Unexpected extension')
    window = np.s_[52:92,44:92]
    digest = hashlib.sha256(q[window].astype(float).tobytes()+ok[window].tobytes()).hexdigest()
    if digest!='356d6c3d1416edfcf6eb43b0792c7709a91faa14f662df60e1fbfeb83d590c0d':
        raise ValueError('Extension differs from the public fiber card')
    return np.concatenate((p[s],q[s]))


def nearest(points, root, strict):
    # Same quarter-grid samples as turn_check. Reduce the search to the point
    # bounding box expanded by 28 voxels plus one 36-voxel cell, keeping
    # larger cells separately. Long cells always enter the full sample search.
    low, high = points.min(0)-tc.REACH-36, points.max(0)+tc.REACH+36
    active = np.zeros((512,)*3,bool)
    active[tuple(slice(max(0,int(a//64)),int(b//64)+1) for a,b in zip(low,high))] = True
    out = np.zeros((len(points),len(NEW)),tc.DTYPE)
    out['d'] = np.inf
    for j,i in enumerate(NEW):
        folder = root/'turns'/f'PHerc0139_t{i:03d}'
        q = np.stack([tifffile.imread(folder/(k+'.tif')) for k in 'xyz'],-1)
        mark = tifffile.imread(folder/'mark.tif')
        if (q.shape!=(*mark.shape,3) or not np.isfinite(q).all()
                or not np.isin(mark,[0,1,2,3,4]).all()):
            raise ValueError('Unexpected turn data')
        keep = mark==1 if strict else np.isin(mark,[1,2,3])
        xyz,clear = tc.cloud(q,np.where(keep,90,255),active)
        if not len(xyz):
            continue
        tree = cKDTree(xyz,balanced_tree=False,compact_nodes=False)
        d,ix = tree.query(points,distance_upper_bound=tc.REACH)
        hit = np.isfinite(d)
        out['d'][:,j] = d
        out['turn'][hit,j] = i
        out['p'][hit,j] = xyz[ix[hit]]
        out['clear'][hit,j] = clear[ix[hit]]
    idx = np.argsort(out['d'],axis=1,kind='stable')[:,:2]
    best = np.take_along_axis(out,idx,axis=1)
    if np.isin(best['turn'],[NEW[0],NEW[-1],49,61]).any():
        raise ValueError('Expand range or update old edge test before using this case')
    return best


def classify(match, root):
    a,b = np.split(match,2)
    center = np.loadtxt(root/'centre.csv',delimiter=',',skiprows=1).T
    target, status = tc.status(a), tc.status(b)
    delta = abs(tc.winding(a[:,0],center)-tc.winding(b[:,0],center))
    return target, status, delta


def summarize(version, rule, data, restrict=None):
    target, status, delta = data
    ok = target==0
    subset = np.ones(len(ok),bool) if restrict is None else restrict
    paired = ok & (status==0)
    col = np.arange(len(ok)) % 40
    for i in [-1,0,1,2,3,4]:
        m = subset if i==-1 else subset & (col//8==i)
        held, both = ok&m, paired&m
        yield dict(version=version,marks=rule,cohort='all_targets' if restrict is None else 'shared_targets',
                   columns='all' if i==-1 else f'{8*i+1}-{8*i+8}',
                   requested=int(m.sum()),target_far=int((m & (target==1)).sum()),
                   proposal_far=int((m & (status==1)).sum()),target_clear=int(held.sum()),
                   same=int((both & (delta<.5)).sum()),different=int((both & (delta>=.5)).sum()),
                   unresolved=int((held & ~paired).sum()),
                   **{key:int((held & (status==n)).sum())
                      for n,key in enumerate(['far','boundary','excluded','ambiguous'],1)})


def run(points,old,new,out,offline):
    tc.verify(old)
    fetch(new,offline)
    original = classify(tc.match(points,old),old)
    rows = list(summarize('1.0','90',original))
    with (HERE/'turn_comparison.csv').open() as f:
        earlier = next(x for x in csv.DictReader(f) if x['case']==NAME and x['subset']=='all')
    if any(int(earlier[k])!=rows[0][k] for k in ('target_clear','same','different')):
        raise ValueError('Original comparison changed')
    updated = classify(nearest(points,new,True),new)
    relaxed = classify(nearest(points,new,False),new)
    rows.extend(summarize('1.1','1',updated))
    rows.extend(summarize('1.1','1+2+3',relaxed))
    # Compare the same target locations across releases. A proposal can
    # still be too far away or ambiguous in either release.
    shared = (original[0]==0) & (updated[0]==0)
    rows.extend(summarize('1.0','90',original,shared))
    rows.extend(summarize('1.1','1',updated,shared))
    for r in rows:
        if (r['same']+r['different']+r['unresolved']!=r['target_clear'] or
                sum(r[x] for x in ('far','boundary','excluded','ambiguous'))!=r['unresolved']):
            raise ValueError('Counts do not reconcile')
    with out.open('x',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('cases','pred','old','new','out'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--offline',action='store_true')
    args = cli.parse_args()
    points = inputs(args.cases/NAME/'arrays.npz',args.pred/(NAME+'.npz'))
    run(points,args.old,args.new,args.out,args.offline)
