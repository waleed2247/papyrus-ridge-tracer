"""Recompute the one-guide selectors from the saved distance and score tables."""
from argparse import ArgumentParser
from collections import Counter
import math
from pathlib import Path
from report import check, load


def tally(path):
    check(path)
    table = load(path/'guides.csv')
    base = load(path/'results.csv')
    modes = ('wide','joint','pilot')
    variants = ('center','minus','plus')
    rules = [k+'_'+tag for k in variants for tag in ('two','three')]
    for r, b in zip(table,base,strict=True):
        if (r['group'],r['patch'])!=(b['group'],b['patch']):
            raise ValueError('patch mismatch')
        for m in modes:
            r[m]=int(r[m])
            if not (0<=r[m]<=1479 and 0<=int(b[m+'_wrong'])-r[m]<=121):
                raise ValueError('invalid masked score')
        for k in variants:
            d={m:float(r[k+'_'+m+'_distance']) for m in modes}
            if not all(math.isfinite(v) and v>=0 for v in d.values()):
                raise ValueError('invalid distance')
            for tag, choices in [('two',('wide','pilot')),('three',modes)]:
                if r[k+'_'+tag]!=min(choices,key=d.get):
                    raise ValueError('selection mismatch')
    for key in ['g','a45','a55','n','l','comparison']:
        batch=[r for r in table if (r['group']!='g' if key=='comparison' else r['group']==key)]
        print(key,len(batch),'patches /',len(batch)*1479,'positions')
        def errors(name):
            return [r[r[name]] if name in rules else r[name] for r in batch]
        for m in list(modes)+rules:
            z = errors(m)
            print(m,sum(z),sum(10*x>1479 for x in z),dict(Counter(r[m] for r in batch)) if m in rules else '')
        for m in ('wide','center_two'):
            d=[a-b for a,b in zip(errors('center_three'),errors(m),strict=True)]
            print('three vs',m,'better / same / worse',sum(i<0 for i in d),d.count(0),sum(i>0 for i in d))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path,nargs='?',default=Path(__file__).resolve().parent)
    tally(p.parse_args().path)
