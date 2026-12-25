"""Check sensitivity to CT settings without transferring winding decisions to new geometry."""
import argparse
import csv
import hashlib
from itertools import combinations
from pathlib import Path

import numpy as np

import rescue
from cards import save
from edge import MODES, CELL
from measure import extension

HERE = Path(__file__).resolve().parent


def least_seen(share, count, total):
    """Integer denominator compatible with share printed to four decimals.

    Include both endpoints of the rounding interval. The result is a lower bound.
    """
    if not 0 <= share <= 1 or count not in ('pass','flag'):
        raise ValueError('Invalid winding record')
    if share == 0 and count == 'flag':
        return 0
    first = 30 if count == 'pass' else 1
    for n in range(first, total+1):
        votes = round(n*share)
        if 1 <= votes <= n and abs(share-votes/n) <= 0.000050000001:
            return n
    raise ValueError('No compatible vote count')


def spread(fits, target):
    pos = [q[target].astype(float) for q,v in fits]
    diam = np.maximum.reduce([np.linalg.norm(a-b,axis=1) for a,b in combinations(pos,2)])
    ok = all(v[target].all() for q,v in fits)
    return [bool(ok and (diam > pitch*CELL).sum()*10 <= len(diam)) for pitch in (.5,1.,2.)]


def read(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    table = {(r['case'],r['mode']): r for r in rows}
    if len(table)!=52 or len(rows)!=52:
        raise ValueError('Expected 52 unique case and mode combinations')
    return table


def audit(cases, stress, external):
    trials, _ = rescue.load_cases(external)
    fits, cut = read(HERE/'stress_fits.csv'), read(HERE/'cutter.csv')
    for name, original, _, _, _ in trials:
        if original.size > 80:
            continue
        with np.load(cases/name/'arrays.npz',allow_pickle=False) as f:
            known,target,approved = f['K'], f['S'], f['P'][f['K']]
        surfaces = {}
        chosen = []
        for mode in MODES:
            d,c = fits[name,mode],cut[name,mode]
            with np.load(stress/mode/'pred'/(name+'.npz'),allow_pickle=False) as f:
                q,v = f['Q'],f['VQ']
                selected = int(f['selected'])
            local,ok = extension(q,v,known,target)
            if (not np.array_equal(q[known],approved) or int(c['selected']) != selected or
                    int(d['selected']) != selected or int(c['vertices']) != v[::4,::4].sum() or
                    hashlib.sha256(local.tobytes()+ok.tobytes()).hexdigest() != d['geometry_sha256']):
                raise ValueError('Mismatched fit '+name)
            surfaces[mode] = (q,v)
            if selected:
                chosen.append(mode)
        if len(chosen)!=1:
            raise ValueError('Bad selection')
        half, stable, twice = spread(list(surfaces.values()),target)
        base,valid = surfaces[chosen[0]]
        cap = int(valid[::4,::4].sum())
        lower = least_seen(original.agree, original.winding, cap)
        for mode,(q,v) in surfaces.items():
            d,c = fits[name,mode],cut[name,mode]
            # A hit on an unchanged vertex persists for the same numbered tracks,
            # angular convention and window. This does not preserve the winning vote.
            changed = int((valid & (~v | np.any(base != q,axis=2)))[::4,::4].sum())
            common = max(0,lower-changed)
            strong = 3*int(d['seed6']) >= int(d['local6']) > 0
            complete = int(d['usable']) == int(d['requested'])
            # When the cutter passed, with nonzero agreement the winding check
            # can only pass (no referral) or flag (a single referral).
            unprotected = complete and strong and c['decision']=='pass'
            primary = mode == chosen[0]
            if primary and (c['decision'] != original.cutter or strong != original.strong):
                raise ValueError('Selected control changed')
            yield dict(case=name,mode=mode,selected=int(primary),
                       size=original.size,cutter=c['decision'],strong=int(strong),
                       min_seen_original=lower,changed_samples=changed,min_hits_preserved=common,
                       would_skip_if_positive=int(unprotected),
                       skip_guaranteed=int(unprotected and common>0),
                       stable_half=int(half),stable=int(stable),stable_double=int(twice),
                       wrong_pct=d['wrong_pct'],failed=d['failed'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cases','stress','external','out'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    save(list(audit(args.cases,args.stress,args.external)),args.out)
