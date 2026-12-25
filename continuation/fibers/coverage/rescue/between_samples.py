"""Stress the nine short proposals while preserving both screens' sampled inputs."""
import argparse
from dataclasses import replace
import hashlib
from pathlib import Path
import sys
import tempfile
import numpy as np
from scipy.interpolate import RegularGridInterpolator
import rescue
import measure
import wrong_cells
import stress_fits
import spatial
from cards import save


ROOT = Path(__file__).resolve().parents[3]


def variants(q, valid, target):
    """Change only requested positions. No target normals or reference XYZ are used."""
    rows, cols = np.where(target)
    first, left = int(rows.min()), int(cols.min())
    n = int(np.ptp(rows)) + 1
    if (n != 40 or len(rows) != n*n or np.ptp(cols)+1 != n or
            not valid[target].all() or first % 4 or left % 4):
        raise ValueError('Expected complete 40 by 40 target starting at a sample')
    yield 'original', q
    a = q.copy()
    knots = np.arange(0, n, 4)
    small = q[first:first+n:4, left:left+n:4].astype(float)
    interp = RegularGridInterpolator((knots, knots), small)
    i, j = np.indices((int(knots[-1])+1,)*2)
    a[first+i, left+j] = interp((i, j))
    yield 'bilinear', a
    normal, usable = measure.geometry(q.astype(float), valid)
    if not usable[target].all():
        raise ValueError('Degenerate normals')
    shape = 1 - np.cos((rows % 4)*np.pi/4)**2 * np.cos((cols % 4)*np.pi/4)**2
    for amp in (0.25, 0.5, 1.0):
        for sign in (-1, 1):
            a = q.copy()
            a[target] = q[target].astype(float) + (sign*amp*shape[:,None])*normal[target]
            yield f'bow_{sign*amp:+g}', a


def sampled(q, v):
    # Mirror onesheet_check.tif_grid including the invalid sentinel.
    return np.where(v[::4,::4,None], q[::4,::4], -1).astype('f4').tobytes()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('upstream','cases','pred','cache','external','out'):
        p.add_argument(arg,type=Path)
    p.add_argument('--offline', action='store_true')
    args = p.parse_args()
    indexed, cards = rescue.load_cases(args.external)
    specs = wrong_cells.expected(ROOT, args.upstream)
    sys.path.insert(0,str(args.upstream))
    import torch
    torch.set_num_threads(1)
    extra = {'40_19_38': '588317e151d698f5f22ade87e7ab42db5f339dc11e03a54e865fd882b4f09523'}
    field = stress_fits.fiber_field(ROOT, args.cache, args.offline, extra)
    results = []
    for name,x,unique,failed,wrong in indexed:
        if x.size != 40:
            continue
        info, _, pin = specs[name]
        with np.load(args.cases/name/'arrays.npz', allow_pickle=False) as a:
            known, target = a['K'], a['S']
        with np.load(args.pred/(name+'.npz'), allow_pickle=False) as a:
            base, valid = a['Q'], a['VQ']
        coarse = sampled(base, valid)
        for label, q in variants(base, valid, target):
            if not np.array_equal(q[~target], base[~target]) or sampled(q, valid) != coarse:
                raise ValueError('A supplied point or a coarse sample changed')
            local, ok = measure.extension(q, valid, known, target)
            maps = measure.measure(local, ok, field)
            near, seed = [int((maps[key] <= 36).sum()) for key in ('local2','seed2')]
            trial = replace(x, local=near, seed=seed, complete=bool(maps['usable'].all()))
            d = rescue.decisions(trial)
            spread = spatial.stats(maps["local2"], maps["seed2"])
            weak = d["either"] and not (trial.eligible and spread["seed_spans"])
            with tempfile.TemporaryDirectory() as tmp:
                np.savez(Path(tmp)/(name+'.npz'), Q=q, VQ=valid, selected=False)
                metrics = stress_fits.evaluate(args.cases,Path(tmp),info,pin)
            if label == 'original':
                h = hashlib.sha256(local.tobytes()+ok.tobytes()).hexdigest()
                if (h != cards[name]['geometry_sha256'] or trial != x or
                        metrics['failed'] != failed or metrics['wrong_pct'] != wrong):
                    raise ValueError('Original trial did not reproduce')
            shift = np.linalg.norm(q[target].astype(float) - base[target], axis=1)
            results.append(dict(case=name, variant=label, distinct=unique,
                    sampled_sha256=hashlib.sha256(coarse).hexdigest(),
                    max_shift=round(float(shift.max()),6), mean_shift=round(float(shift.mean()),6),
                    local6=near, seed6=seed, cutter=x.cutter, winding=x.winding,
                    baseline=int(d['either']), review=int(d['drop_supported']),
                    **spread, review_seed=int(weak),
                    wrong=metrics['wrong'], wrong_pct=metrics['wrong_pct'], failed=metrics['failed']))
        print(name, flush=True)
    if len(results) != 72:
        raise ValueError('Missing trials')
    save(results, args.out)


if __name__ == '__main__':
    main()
