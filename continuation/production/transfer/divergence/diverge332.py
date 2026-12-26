"""Choose a simulated guide from two predictions, then test placement on common masks."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2]/"joint/effort")]
import prepare332
from prepare332 import SPACING, digest, references, upstream
from score332 import read_surface, truth, measure, area

from policy import HERE as EFFORT, MODES, action, load, meshes, write
from guide import distance
from area import eligible, measure as old_measure

FIXED = (20, 69)
OFFSETS = (0, -3, 3)


def place(wide, gp):
    """Predict from two registered 40×80 grids, in L2 voxels, without the reference."""
    a, b = np.asarray(wide, float), np.asarray(gp, float)
    if (a.shape != (40,80,3) or b.shape != a.shape or not np.array_equal(a[:,:40], b[:,:40])
            or not np.isfinite([a,b]).all() or (a <= 0).any() or (b <= 0).any()):
        raise ValueError('unregistered, invalid or incomplete meshes')
    n = np.cross(*np.gradient(a, axis=(0,1)))
    length = np.linalg.norm(n,axis=2)
    if length.min() <= 1e-8:
        raise ValueError('degenerate CT grid')
    gap = abs(np.sum((b-a)*n,axis=2)/length)[:,40:]
    neighborhoods = np.lib.stride_tricks.sliding_window_view(gap, (11,11))
    median = np.median(neighborhoods, axis=(2,3))
    peak = median.max(axis=0)
    crossing = np.flatnonzero(peak >= SPACING/2)
    j = int(crossing[0] if len(crossing) else peak.argmax())
    i = int(median[:,j].argmax())
    return dict(row=i+5, col=j+45, crossed=int(len(crossing)>0), gap=round(float(peak[j]),9))


def predict(fits, pairs):
    records = load(EFFORT/'fits43.csv')
    if load(fits/'predictions.csv') != records:
        raise ValueError('changed CT inventory')
    ranks = {r['patch']:int(r['priority_rank']) for r in load(EFFORT/'queue43.csv')}
    if len(records)!=43 or set(ranks.values())!=set(range(1,44)):
        raise ValueError('changed priority order')
    for rec in records:
        name = rec['patch']
        a = meshes(fits,rec)['wide']
        b = read_surface(pairs/name/'run/surface',a)
        yield dict(case=name, rank=ranks[name], **place(a,b), gp_sha256=digest(b))


def common(row,col):
    use = eligible()
    use[row-5:row+6,col-45:col-34] = False
    return use


def trial(work, fits, pairs, points):
    records = {r['patch']:r for r in load(EFFORT/'fits43.csv')}
    old = {r['patch']:r for r in load(EFFORT/'new43.csv')}
    chosen = {r['case']:r for r in points}
    hashes = {(r['case'],r['method']):r['xyz_sha256'] for r in load(Path(prepare332.__file__).with_name('counts.csv'))}
    for info,p in references(work):
        if info['cohort']!='graph':
            continue
        name = info['case']
        row = chosen[name]
        point = row['row'],row['col']
        use = common(*point)
        ref = truth(p)
        _,n,_,_,weights = ref
        current = dict(**row, sites=int(use.sum()), eligible=area(weights,~use))
        q = meshes(fits,records[name])
        if not np.array_equal(q['wide'][:,:40],p[:,:40]):
            raise ValueError('wrong seed')
        for method,location in [('growpatch','run/surface'),('smooth','smooth/surface.tifxyz')]:
            q[method] = read_surface(pairs/name/location,p)
            if digest(q[method])!=hashes[name,method]:
                raise ValueError('changed '+method+' mesh')
        for m,g in q.items():
            _,codes = measure(ref,g.astype(float))
            bad = codes!=0
            if m in MODES:
                prior = old_measure(weights,bad)
                if prior!=(float(old[name][m+'_area']),int(old[name][m+'_bad'])):
                    raise ValueError('old mask mismatch')
            current[m+'_bad'] = int((bad & use).sum())
            current[m+'_area'] = area(weights,bad|~use)
        for placement,idx in [('fixed',FIXED),('split',point)]:
            guides = p[idx].astype(float)+np.array(OFFSETS)[:,None]*n[idx]
            distances = {m:distance(guides,q[m]) for m in MODES}
            for j,k in enumerate(('center','minus','plus')):
                d = {m:float(distances[m][j]) for m in MODES}
                if placement=='fixed' and any(abs(v-float(old[name][k+'_'+m+'_distance']))>1e-8
                                              for m,v in d.items()):
                    raise ValueError('old guide distance mismatch')
                for mode in ('guard','nearest'):
                    current[f'{placement}_{k}_{mode}'] = action(d,guard=(mode=='guard'))
        yield current


def summarize(rows):
    if len(rows)!=43 or sorted(int(r['rank']) for r in rows)!=list(range(1,44)):
        raise ValueError('incomplete rows')
    def group(arm, key, budget, comparator='wide'):
        def value(r,m):
            m = m if m in ('growpatch','smooth','wide') else (
                r[m] if int(r['rank'])<=budget else 'wide')
            a,b = float(r[m+'_area']),int(r[m+'_bad'])
            if not 0<=a<=float(r['eligible']) or not 0<=b<=int(r['sites']):
                raise ValueError('invalid masked score')
            return a,b,int(10*b>int(r['sites']))
        x = np.array([value(r,arm) for r in rows])
        y = np.array([value(r,comparator) for r in rows])
        d = x-y
        return dict(placement=key, requests=budget, rule=arm, against=comparator,
                    area=round(float(x[:,0].sum()),9), bad=int(x[:,1].sum()), failed=int(x[:,2].sum()),
                    gained=round(float(d[:,0].sum()),9), up=int((d[:,0]>0).sum()), down=int((d[:,0]<0).sum()),
                    rescued=int((d[:,2]<0).sum()), lost=int((d[:,2]>0).sum()))
    for m in ('wide','growpatch','smooth'):
        yield group(m,m,0)
    for count in (21,43):
        for mode in ('guard','nearest'):
            for offset in ('center','minus','plus'):
                baseline = f'fixed_{offset}_{mode}'
                adaptive = f'split_{offset}_{mode}'
                yield group(baseline,'fixed',count)
                yield group(adaptive,'split',count)
                yield group(adaptive,'split',count,baseline)


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    for key in ('work','up','fits','pairs','out'):
        cli.add_argument(key,type=Path)
    a = cli.parse_args()
    upstream(a.up)
    import torch
    torch.set_num_threads(1)
    a.out.mkdir()
    points = list(predict(a.fits,a.pairs))
    write(a.out/'points.csv',points)
    print('Threshold reached on',sum(r['crossed'] for r in points),'of',len(points),flush=True)
    rows = list(trial(a.work,a.fits,a.pairs,points))
    write(a.out/'decisions.csv',rows)
    write(a.out/'comparison.csv',list(summarize(rows)))
