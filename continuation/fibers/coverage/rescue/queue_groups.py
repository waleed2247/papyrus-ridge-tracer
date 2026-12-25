"""Group flagged surfaces by the exact extension and final eight seed columns."""
import argparse
from collections import defaultdict
from pathlib import Path

import rescue
from cards import save, card, load
from spatial import stats


def groups(inputs):
    collected = defaultdict(list)
    for name,x,key,spans in inputs:
        if not rescue.decisions(x)['either']:
            continue
        collected[key].append((name,x,spans))
    for key,rows in sorted(collected.items()):
        later = all(x.eligible and spans for _,x,spans in rows)
        yield dict(geometry_sha256=key, review='second' if later else 'first',
                   referrals=len(rows), cases='|'.join(name for name,x,s in rows),
                   cutter='|'.join(x.cutter for name,x,s in rows),
                   winding='|'.join(x.winding for name,x,s in rows))


def make(maps, external):
    original, cards = rescue.load_cases(external)
    inputs = []
    for name,x,*_ in original:
        path = maps/(name+'.npz')
        if {k:str(v) for k,v in card(path).items()}!=cards[name]:
            raise ValueError('Changed support data')
        _,_,local,seed,_,key = load(path)
        inputs.append((name,x,key,stats(local,seed)['seed_spans']))
    return list(groups(inputs))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('maps','external','out'):
        cli.add_argument(key,type=Path)
    a = cli.parse_args()
    save(make(a.maps,a.external),a.out)
