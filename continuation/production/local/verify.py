"""Measure local distortion relative to the original smooth fit, without scores.

Use the benchmark's top-left to bottom-right diagonal. Include the intact
checked strip in the mesh so that edges across the join count. A reversal
means a changed triangle normal rotated by at least 90 degrees. A fold is a
pair of adjacent nondegenerate triangle normals at least 90 degrees apart.
These diagnostics do not detect remote self-intersections or certify sheet
identity. Stretch and area ratios use the old surface as the denominator.
"""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

PARENT = Path(__file__).resolve().parents[1]
EPS = 1.e-8


def dot(x, y):
    return np.einsum('...i,...i->...', x, y)


def norm(x):
    return np.sqrt(dot(x, x))


def limits(values):
    if values.size == 0:
        return '', ''
    return round(float(values.min()), 8), round(float(values.max()), 8)


def frames(q):
    a, b, c, d = q[:-1,:-1], q[1:,:-1], q[1:,1:], q[:-1,1:]
    u = np.stack((b-a, c-a), axis=2)
    v = np.stack((c-a, d-a), axis=2)
    n = np.cross(u, v)
    return n, norm(n), dot(u,u), dot(u,v), dot(v,v)


def folds(n, length):
    # The first face borders the left and lower edges of its quad.
    # The second face borders its upper and right edges.
    a, b = n[:,:,0], n[:,:,1]
    x, y = (length > EPS).transpose(2,0,1)
    return np.concatenate([m.ravel() for m in (
        x & y & (dot(a,b) <= 0),
        x[:,1:] & y[:,:-1] & (dot(a[:,1:], b[:,:-1]) <= 0),
        x[:-1] & y[1:] & (dot(a[:-1], b[1:]) <= 0))])


def edges(q):
    return np.concatenate([a.reshape(-1,3) for a in
                           (q[1:]-q[:-1], q[:,1:]-q[:,:-1], q[1:,1:]-q[:-1,:-1])])


def inspect(old, new):
    """Audit two finite dense XYZ grids in registered order, including the seed."""
    old, new = np.asarray(old,float), np.asarray(new,float)
    if (old.shape != new.shape or old.ndim != 3 or old.shape[-1] != 3 or
            min(old.shape[:2]) < 2 or not np.isfinite(old).all() or not np.isfinite(new).all()):
        raise ValueError('invalid surface pair')
    shift = norm(new-old)
    move = shift > 0
    a, b, c, d = move[:-1,:-1], move[1:,:-1], move[1:,1:], move[:-1,1:]
    affected = np.stack((a | b | c, a | c | d), axis=2)
    seam = np.concatenate([m.ravel() for m in
                           (move[1:] ^ move[:-1], move[:,1:] ^ move[:,:-1], c ^ a)])
    eo, en = edges(old), edges(new)
    lo, ln = norm(eo), norm(en)
    defined_edge = seam & (lo > EPS)
    seam_lo, seam_hi = limits(ln[defined_edge]/lo[defined_edge])
    o, A, x, y, z = frames(old)
    n, B, u, v, w = frames(new)
    prior = folds(o, A)
    after = folds(n, B)
    valid = affected & (A > EPS)
    area = B[valid]/A[valid]
    amin, amax = limits(area)
    # The generalized eigenvalues of the two Gram matrices are squared
    # principal stretches. Compute the smaller stretch from the area ratio.
    trace = (x[valid]*w[valid] + z[valid]*u[valid] - 2*y[valid]*v[valid])/A[valid]**2
    high = np.sqrt((trace + np.sqrt(np.maximum(trace**2-4*area**2, 0)))/2)
    low = np.divide(area, high, out=np.zeros_like(area), where=high>0)
    oriented = valid & (B > EPS)
    cosine = dot(o[oriented],n[oriented]) / (A[oriented]*B[oriented])
    angle = np.degrees(np.arccos(cosine.clip(-1,1)))
    return dict(changed=int(move.sum()), max_shift_vox=round(float(shift.max()),8),
                triangles=int(affected.sum()), area_ratio_min=amin, area_ratio_max=amax,
                normal_turn_max_deg=limits(angle)[1], reversals=int((cosine<=0).sum()),
                old_folds=int(prior.sum()), new_folds=int((after & ~prior).sum()),
                old_collapsed_edges=int((lo<=EPS).sum()),
                new_collapsed_edges=int(((ln<=EPS) & (lo>EPS)).sum()),
                old_degenerate_faces=int((A<=EPS).sum()),
                touched_degenerate_faces=int(((A<=EPS) & affected).sum()),
                new_degenerate_faces=int(((B<=EPS) & (A>EPS)).sum()),
                min_stretch=limits(low)[0], max_stretch=limits(high)[1],
                severe_strain=int(((low<.5-1e-8) | (high>2+1e-8)).sum()),
                seam_edges=int(seam.sum()), seam_min_ratio=seam_lo, seam_max_ratio=seam_hi,
                seam_step_vox=round(float(norm((en-eo)[seam]).max(initial=0)),8))


def load(path, seed, known, target, expected=None):
    with np.load(path,allow_pickle=False) as f:
        q, valid = f['Q'], f['VQ']
    if (q.shape != known.shape+(3,) or q.dtype != np.dtype('<f4') or
            valid.dtype != bool or not np.array_equal(valid,known | target) or
            not np.isfinite(q).all() or not (q[valid]>0).all() or not (q[~valid]==-1).all() or
            not np.array_equal(q[known],seed.reshape(-1,3))):
        raise ValueError('invalid grid, changed padding or moved seed '+str(path))
    xyz = q[valid]
    digest = sha256(xyz.tobytes()).hexdigest()
    if expected is not None and expected != digest:
        raise ValueError('baseline hash mismatch '+str(path))
    return xyz.reshape(len(seed),-1,3), digest


def verify(work, candidate):
    sys.path.insert(0,str(PARENT))
    from check_direct import TRIALS, paths, approved
    with (PARENT/'direct.csv').open(newline='') as f:
        pins = [r for r in csv.DictReader(f) if r['method']=='smooth']
    if len(pins)!=5 or {r['case'] for r in pins}!=set(TRIALS.values()):
        raise ValueError('unexpected smooth inventory')
    for trial, case in TRIALS.items():
        seed, k, s = approved(work/'cases'/case)
        if (seed.shape!=(320,40,3) or k.shape!=(424,424) or
                not k[52:372,12:52].all() or not s[52:372,52:372].all()):
            raise ValueError('unexpected registration')
        _, fits = paths(work,trial)
        pin, = [r['xyz_sha256'] for r in pins if r['case']==case]
        name = case+'.npz'
        old, _ = load(fits[2]/name,seed,k,s,pin)
        new, digest = load(candidate/name,seed,k,s)
        yield dict(trial=trial,case=case,**inspect(old,new),xyz_sha256=digest)


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('candidate',type=Path)
    args = parser.parse_args()
    records = list(verify(args.work,args.candidate))
    writer = csv.DictWriter(sys.stdout,fieldnames=list(records[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
