"""Score five complete registered extensions and the boundary of the local edit.

Use after generating the candidate files. No score masks or references are inputs
to the repair. The first two arms reuse the prior upstream maps after validating
them against the registered XYZ hashes, published scores and categorical maps.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit import STEPS, ORDER, check, index, maps, require
from check_direct import TRIALS, metrics, paths
from edge import approved
from generate_cases import check_source, digest, metadata
from measure import measure

ARMS = ('growpatch', 'smooth', 'local')
CUTS = tuple(zip(STEPS, STEPS[1:]))


def boundary(changed):
    """Both ends of every changed/unchanged grid edge within growth, plus
    changed first-column vertices next to the fixed seed. No exterior padding.
    """
    if changed.ndim != 2 or changed.dtype != bool or 0 in changed.shape:
        raise ValueError('expected a nonempty 2D bool mask')
    out = np.zeros_like(changed)
    vertical = changed[:-1] ^ changed[1:]
    horizontal = changed[:, :-1] ^ changed[:, 1:]
    out[1:] |= vertical
    out[:-1] |= vertical
    out[:, 1:] |= horizontal
    out[:, :-1] |= horizontal
    out[:, 0] |= changed[:, 0]
    return out


def load_fit(path, k, s, seed):
    with np.load(path, allow_pickle=False) as f:
        q, valid = f['Q'], f['VQ']
    require(q.dtype == np.dtype('<f4') and q.shape == k.shape + (3,)
            and valid.dtype == bool and np.array_equal(valid, k | s)
            and np.isfinite(q[valid]).all() and (q[valid] > 0).all()
            and np.array_equal(q[k], seed.reshape(-1,3)), 'registration '+str(path))
    code = hashlib.sha256(q[valid].astype('<f4').tobytes()).hexdigest()
    return q[s].reshape(320, 320, 3), code


def checked_map(file, xyz, half, row, expected=None):
    with np.load(file, allow_pickle=False) as f:
        covered = f['covered']
        bad, values = metrics(xyz, f['error'], covered, half)
        require(np.array_equal(bad, f['bad']), 'inconsistent map '+str(file))
    categorical = np.where(covered, bad.astype('u1'), 2)
    if expected is not None:
        require(np.array_equal(categorical, expected), 'different score mask '+str(file))
    check(row, categorical)
    for key, val in values.items():
        require(float(row[key]) == val, ('score mismatch', file, key))
    return bad


def flips(before, after, region=None):
    if region is not None:
        before, after = before[region], after[region]
    return int((before & ~after).sum()), int((~before & after).sum())


def compare(trial, name, gp, smooth, local, changed):
    seam = boundary(changed)
    masks = np.stack([gp, smooth, local, changed, seam])
    row = dict(trial=trial, case=name, changed=int(changed.sum()),
               seam_sites=int(seam.sum()), seam_before=int(smooth[seam].sum()),
               seam_after=int(local[seam].sum()))
    row['seam_fixed'], row['seam_damaged'] = flips(smooth, local, seam)
    bands = []
    for lo,hi in CUTS:
        band = dict(trial=trial, case=name, start=lo, stop=hi, sites=320*(hi-lo))
        for key,mask in zip(ARMS, masks[:3], strict=True):
            band[key+'_bad'] = int(mask[:,lo:hi].sum())
        bands.append(band)
    for key,mask in zip(ARMS, masks[:3], strict=True):
        row[key+'_bad'] = int(mask.sum())
        require(sum(b[key+'_bad'] for b in bands)==row[key+'_bad'], 'missing band')
        if key!='local':
            row['fixed_vs_'+key], row['damaged_vs_'+key] = flips(mask, local)
            for b in bands:
                b['fixed_vs_'+key], b['damaged_vs_'+key] = flips(mask, local, np.s_[:, b['start']:b['stop']])
    return row,bands,masks


def evaluate(work, candidate, out, trial, pin, meta, table, panels):
    name = TRIALS[trial]
    tag, folders = paths(work, trial)
    file = name+'.npz'
    case = work/'cases'/name
    report = json.loads((folders[0]/'run/report.json').read_bytes())
    require(not report['growpatch_failed'] and report['solve_cells']==102400
            and report['covered']==1, 'different GrowPatch run '+trial)
    seed,k,s = approved(case)
    with np.load(case/'arrays.npz', allow_pickle=False) as f:
        require(seed.shape==(320,40,3) and f['V'][k|s].all() and digest(f)==pin,
                'changed mask, seed or reference '+trial)
        xyz = f['P'][s].reshape(320,320,3).astype(float)
    half = meta['case']['spacing_vox']/2
    errors,rows = [],[]
    for j,method in [(0,'growpatch'), (2,'smooth')]:
        published = table[name,method]
        q, code = load_fit(folders[j]/file, k, s, seed)
        folder = work/(tag+method)
        with (folder/'scores.csv').open(newline='') as f:
            row, = csv.DictReader(f)
        require(code == row['xyz_sha256'] and int(row['valid_nodes'])==102400
                and all(published[key]==val for key,val in row.items()), 'changed baseline '+trial)
        errors.append(checked_map(folder/file, xyz, half, row, panels[j]))
        rows.append(dict(trial=trial, **row))
    smooth = q
    current, code = load_fit(candidate/file, k, s, seed)
    row = measure(('local', name, candidate/file, case, pin, meta, out, 200))
    require(row['xyz_sha256']==code and row['valid_nodes']==102400, 'changed candidate '+trial)
    errors.append(checked_map(out/file, xyz, half, row))
    rows.append(dict(trial=trial, **row))
    paired,bands,masks = compare(trial,name,*errors,(current!=smooth).any(axis=-1))
    for r in rows:
        for key in ('score','failed','connected_mm2'):
            paired[r['method']+'_'+key] = r[key]
    return rows,paired,bands,masks


def summarize(rows):
    for arm in ARMS:
        group = [r for r in rows if r['method']==arm]
        require(tuple(r['case'] for r in group)==ORDER, 'incomplete arm '+arm)
        record = dict(method=arm, cases=len(group),
                      score=sum(Decimal(str(r['score'])) for r in group)/len(group))
        for key in ('valid_nodes', 'failed', 'bad', 'uncovered', 'distant', 'connected_mm2'):
            record[key] = sum(Decimal(str(r[key])) for r in group)
        require(record['valid_nodes']==512000, 'incomplete growth '+arm)
        yield record


def save(path, rows):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('work','up','candidate','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--jobs', type=int, choices=range(1,6), default=1)
    args=p.parse_args()
    up=args.up.resolve()
    pins = check_source(up)
    meta = metadata(up)
    sys.path.insert(0, str(up))
    import torch
    torch.set_num_threads(1)
    table=index('direct.csv',('growpatch','snap','smooth'))
    published=maps('direct.svg')
    args.out.mkdir()
    scores,paired,bands,masks = [],[],[],{}
    def run(i):
        trial,name = list(TRIALS.items())[i]
        require(name==ORDER[i], 'wrong trial order')
        return evaluate(args.work,args.candidate,args.out,
            trial,pins['cases'][name],meta[name],table,published[i])
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for records,pair,parts,mask in pool.map(run, range(len(TRIALS))):
            scores.extend(records)
            paired.append(pair)
            bands.extend(parts)
            masks[pair['trial']]=mask
    totals=list(summarize(scores))
    for name,rows in [('scores',scores),('paired',paired),('bands',bands),('summary',totals)]:
        save(args.out/(name+'.csv'), rows)
    # Each trial has five bool panels in GP, smooth, local, changed and seam order.
    np.savez_compressed(args.out/'masks.npz', **masks)
    for r in totals:
        print(r['method'], 'mean', r['score'], 'bad',r['bad'], 'failures',r['failed'],
              'connected mm2', r['connected_mm2'])


if __name__=='__main__':
    main()
