"""Compare supported and unsupported positions inside matched depth columns."""
from pathlib import Path
import argparse
import csv
from cards import save


def summary(out):
    def rows(p):
        with (out/p).open() as f:
            return list(csv.DictReader(f))
    tests=rows('within.csv')
    cases=rows('audit.csv')
    groups={'all':lambda r: True, 'unique':lambda r: r['unique_representative']=='1',
            'omit_fill':lambda r: r['case']!='0139_w058__07_extend_side_k40_s320__L0'}
    for size in ('40','80','160','320'):
        groups[size]=lambda r,sz=size: r['size']==sz
    for group,flt in groups.items():
        names={r['case'] for r in cases if flt(r)}
        for method in ['local6','seed6','local3','local9','presence']:
            data=[r for r in tests if r['case'] in names and r['method']==method]
            if len(data)!=len(names):
                raise ValueError('case mismatch')
            def total(k):
                return sum(float(r[k]) for r in data)
            def pct(a,b):
                return round(100*a/b,5) if b else ''
            d=[float(r['difference_pp']) for r in data if r['difference_pp']]
            yield dict(group=group,method=method,trials=len(data),compared=len(d),
                       less_error_near=sum(x>0 for x in d),more_error_near=sum(x<0 for x in d),
                       near=int(total('near')),far=int(total('far')),
                       near_pct=pct(total('near_wrong'),total('near')),
                       far_pct=pct(total('far_wrong'),total('far')),
                       pairs=int(total('pairs')),
                       matched_near_pct=pct(total('weighted_near_wrong'),total('pairs')),
                       matched_far_pct=pct(total('weighted_far_wrong'),total('pairs')),
                       equal_case_gap_pp=round(sum(d)/len(d),5) if d else '')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    a=cli.parse_args()
    save(list(summary(a.out)),a.out/'groups.csv')
