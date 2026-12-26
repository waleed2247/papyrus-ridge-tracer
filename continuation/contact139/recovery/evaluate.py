"""Verify a paired prediction lock, then replay AndreasHad's contact metric."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

import numpy as np
from scipy.spatial import cKDTree
import tifffile

SCORER = '4f7490fe28035526838112b82f8302032f1e0cacb43de56a91e3a6b367b0b698'
ARMS = ('base','recovered')


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def verify(root, n):
    records = []
    for i in range(1,n+1):
        r = json.loads((root/f'{i:02d}.json').read_text())
        if i != r['nr']:
            raise ValueError('Wrong patch ID')
        grids = []
        for arm in ARMS:
            q = root/arm/f'{i:02d}.tifxyz'
            a = np.stack([tifffile.imread(q/(k+'.tif')) for k in 'xyz'],axis=-1)
            if a.shape!=(121,121,3) or a.dtype!=np.dtype('<f4') or not np.isfinite(a).all():
                raise ValueError('Bad geometry')
            if sha256(a.tobytes()).hexdigest()!=r[arm]:
                raise ValueError('Grid hash mismatch')
            grids.append(a)
        a,b = grids
        if not np.array_equal(a>0,b>0) or not np.array_equal(a[60,60],b[60,60]):
            raise ValueError('Support or anchor changed')
        if r['refused'] and not np.array_equal(a,b):
            raise ValueError('Refusal changed the output')
        record = {k:r[k] for k in ('nr','base','recovered','refused')}
        if 'ct' in r:
            record['raw_chunks_sha256'] = digest(r['ct'])
        records.append(record)
    return records


def measure(scorer, folder, f):
    raw = scorer.walk(folder, f, 4.5)
    # Check the unrounded crossing and first coverage loss for the 2 mm endpoint.
    xyz, _, rim, hole = scorer.dense(folder)
    lengths = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(f,axis=0),axis=1))]
    u = np.arange(0.,lengths[-1])
    p = np.stack([np.interp(u,lengths,x) for x in f.T],-1)
    e,ix = cKDTree(xyz).query(p)
    outside = np.flatnonzero((e>1)&rim[ix])
    stop = int(outside[0]) if outside.size else len(p)
    if stop<1 or e[0]>1:
        raise ValueError('Bad initial alignment')
    holes = np.flatnonzero((e[:stop]>1)&hole[ix[:stop]])
    bad = np.flatnonzero((e[:stop]>4.5)&~hole[ix[:stop]])
    first = int(bad[0]) if len(bad) else stop-1
    if raw['mm'] != (round(first*scorer.UM/1000,2) if len(bad) else None):
        raise ValueError('Disagreement with evaluator')
    if raw['ends']!=round((stop-1)*scorer.UM/1000,2):
        raise ValueError('Edge mismatch')
    reason = 'over' if len(bad) else ('edge' if len(outside) else 'walk_end')
    if len(holes) and holes[0]<=first:
        first, reason = max(int(holes[0])-1,0), 'hole'
    mm = first*scorer.UM/1000
    return mm,reason


def score(root, lock, traces, output):
    import contact_score as scorer
    if sha256(Path(scorer.__file__).read_bytes()).hexdigest()!=SCORER:
        raise ValueError('Unexpected scorer')
    with np.load(traces,allow_pickle=False) as z:
        if len(z.files)!=len(lock):
            raise ValueError('Missing or extra paths')
        paths = [z[str(i+1)] for i in range(len(lock))]
    if len(lock)==20:
        info = json.loads(Path(__file__).with_name('draw.json').read_text())
        key = sha256(b''.join(v.astype('<f8').tobytes() for v in paths)).hexdigest()
        if key!=info['ordered_paths'] or (root/'starts.sha256').read_text()!=info['starts']:
            raise ValueError('Draw mismatch')
    rows = []
    for entry, f in zip(lock,paths):
        i = entry['nr']
        r = json.loads((root/f'{i:02d}.json').read_text())
        row = dict(nr=i, refused=int(entry['refused']))
        for name in ARMS:
            mm,reason = measure(scorer, root/name/f'{i:02d}.tifxyz', f)
            row[name+'_mm'] = round(mm,6)
            row[name+'_event'] = reason
            row[name+'_2mm'] = int(mm>=2)
        row['delta_capped_mm'] = round(min(2,row['recovered_mm'])-min(2,row['base_mm']),6)
        for k in ('baseline_s','recovery_s','max_shift'):
            row[k] = round(r[k],4)
        row['changed_vertices'] = r['changed']
        row['vertices'] = r['before']['vertices']
        for k in ('before','proposed'):
            for metric in ('max_dihedral_deg','p99_dihedral_deg','edge_vox_max','min_seed_to_boundary_mm'):
                row[k+'_'+metric] = round(r[k][metric],4)
        rows.append(row)
    with output.open('x',newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for name in ARMS:
        x = [r[name+'_mm'] for r in rows]
        print(name,'held',sum(t>=2 for t in x),'median',median(x),
              'mean capped',mean(min(2,t) for t in x))
    for k in ('base_2mm','base_mm','delta_capped_mm'):
        d = [r[k.replace('base','recovered')]-r[k] if k.startswith('base') else r[k] for r in rows]
        print(k,'gained, lost, tied',sum(v>0 for v in d),sum(v<0 for v in d),sum(v==0 for v in d))
    print('refusals',sum(r['refused'] for r in rows))
    print('mean fit, incremental seconds',*(mean(r[k] for r in rows) for k in ('baseline_s','recovery_s')))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('count',type=int,choices=(12,20))
    cli.add_argument('lock', type=Path)
    cli.add_argument('--traces',type=Path)
    cli.add_argument('--output',type=Path)
    a = cli.parse_args()
    entries = verify(a.root,a.count)
    if a.traces is None:
        with a.lock.open('x') as f:
            json.dump(entries,f,indent=2)
            f.write('\n')
    else:
        if entries!=json.loads(a.lock.read_text()) or not a.output:
            raise ValueError('Lock mismatch or missing output')
        score(a.root, entries,a.traces,a.output)
