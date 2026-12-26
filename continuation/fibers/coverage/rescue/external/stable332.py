"""Check the same 100 new vertices at each of the three global sampling offsets."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from predict332 import save
from screen332 import index


def decisions(screen,phases,group):
    seen = {key:{} for key in screen}
    for r in phases:
        if r['group']!=group:
            continue
        counts = seen[r['patch']]
        if r['offset'] in counts or not 0<=int(r['growth_seen'])<=100:
            raise ValueError('Duplicate or invalid phase')
        counts[r['offset']] = int(r['growth_seen'])
    for key,r in screen.items():
        q = seen[key]
        if set(q)!={'0','1','2','all'} or q['0']!=int(r['growth_seen']) or int(r['vertices'])!=200:
            raise ValueError('Unexpected sampling grid')
        base = int(r['review'])
        low = max(q[str(k)] for k in range(3))<50
        mixed = not low and min(q[str(k)] for k in range(3))<50
        yield dict(patch=key,base=base,n0=q['0'],n1=q['1'],n2=q['2'],dense=q['all'],
                   low_all_three=int(low),unstable=int(mixed),review=int(base or low))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for s in ('screen','phases','out'):
        cli.add_argument(s,type=Path)
    a=cli.parse_args()
    with a.phases.open() as f:
        rows=list(decisions(index(a.screen),csv.DictReader(f),a.screen.stem))
    save(a.out,rows)
