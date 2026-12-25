"""Test whether support spans the entire extension rather than a single corner."""
import argparse
from pathlib import Path

import numpy as np

import rescue
from cards import load, save, card
from alternate import read

HERE = Path(__file__).resolve().parent


def spans(mask, side=8):
    """At least half the transverse squares occupied at every growth distance."""
    n, tail = divmod(len(mask), side)
    if tail or mask.shape != (n*side, n*side) or mask.dtype != bool or not n:
        raise ValueError('Bad support grid')
    seen = mask.reshape(n,side,n,side).any(axis=(1,3))
    return bool((2*seen.sum(axis=0) >= n).all())


def stats(local2, seed2):
    return dict(local_spans=int(spans(local2<=36)), seed_spans=int(spans(seed2<=36)))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('maps','stress','external','out'):
        cli.add_argument(key,type=Path)
    a = cli.parse_args()
    orig, cards = rescue.load_cases(a.external)
    fits = read(HERE/'stress_fits.csv')
    cutter = read(HERE/'cutter.csv')
    rows = []
    for key,x,_,failed,_ in orig:
        path = a.maps/(key+'.npz')
        if {k:str(v) for k,v in card(path).items()} != cards[key]:
            raise ValueError('Expected original support map '+key)
        _,_,l,s,_,_ = load(path)
        d = rescue.decisions(x)
        r = stats(l,s)
        rows.append(dict(case=key,mode='original',failed=int(failed),**r,
                         cutter=x.cutter, strong=int(x.strong),eligible=int(x.eligible),
                         baseline=int(d['either']),
                         review_local=int(d['either'] and not (x.eligible and r['local_spans'])),
                         review_seed=int(d['either'] and not (x.eligible and r['seed_spans']))))
    for (key,mode),f in sorted(fits.items()):
        path = a.stress/mode/'maps'/(key+'.npz')
        if any(f[k] != str(v) for k,v in card(path).items()):
            raise ValueError('Unexpected alternate support map')
        _,_,l,s,_,_ = load(path)
        r = stats(l,s)
        if f['selected']=='1':
            control = next(t for t in rows if t['case']==key and t['mode']=='original')
            if any(control[k]!=v for k,v in r.items()):
                raise ValueError('Original spatial result changed')
            continue
        strong = 3*int(f['seed6']) >= int(f['local6']) > 0
        rows.append(dict(case=key,mode=mode,failed=int(f['failed']),**r,
                         cutter=cutter[key,mode]['decision'],strong=int(strong),
                         eligible='',baseline='',review_local='',review_seed=''))
    save(rows,a.out)


if __name__=='__main__':
    main()
