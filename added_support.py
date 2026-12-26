"""Bound pooled centerline proximity on added support using eight ScrollGT cards."""
from math import ceil, floor
import json
from pathlib import Path

SCORES = Path(__file__).resolve().parent/'scores'


def bounds(metric):
    # ScrollGT v3 reports the count of positive voxels and rounds precision to 4 dp.
    n = int(metric['pred_length'])
    p = float(metric['precision'])
    if n<=0 or metric['pred_length']!=n or metric['tolerance']!=2 or not 0<=p<=1:
        raise ValueError('invalid metric')
    per10k = round(p*10000)
    if p!=per10k/10000:
        raise ValueError('unexpected precision')
    # Include both rounding boundaries. Counts must be integers.
    return (n,max(0,ceil(n*(2*per10k-1)/20000)),min(n,floor(n*(2*per10k+1)/20000)))


def pool(mode):
    rows = {}
    for path in sorted((SCORES/mode).glob('fibers_s3_*_512.json')):
        r = json.loads(path.read_bytes())
        if (r['target']!=path.stem or r['scoring_version']!=3 or r['split']!='held_out'
                or r['size_class']!=512 or r['tolerance']!=2):
            raise ValueError('unexpected target')
        a = bounds(r['floors']['floor_connected_components'])
        b = bounds(r['metrics'])
        # Both methods retain every original positive voxel. This subtraction
        # is invalid for methods that replace or remove part of the foreground.
        n = b[0]-a[0]
        added = (n,max(0,b[1]-a[2]),min(n,b[2]-a[1]))
        if n<=0 or added[2]<added[1]:
            raise ValueError('incompatible foreground')
        rows[path.stem]=(r['ground_truth_nml']['sha256'],a,added)
    if len(rows)!=8:
        raise ValueError('missing or extra Scroll 3 scores')
    return rows


def describe(rows,index):
    n,lower,upper = (sum(column) for column in zip(*(r[index] for r in rows.values())))
    # Percent bounds rounded out, never in.
    return f'{n:,} voxels, {floor(10000*lower/n)/100:.2f}% to {ceil(10000*upper/n)/100:.2f}%'


if __name__=='__main__':
    a,b = pool('repair'),pool('guarded')
    if {k:r[:2] for k,r in a.items()}!={k:r[:2] for k,r in b.items()}:
        raise ValueError('different original masks or reference identities')
    print('Original',describe(a,1))
    print('Repair additions',describe(a,2))
    print('Guarded additions',describe(b,2))
