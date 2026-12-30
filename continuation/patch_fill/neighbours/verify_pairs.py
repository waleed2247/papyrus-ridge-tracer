"""Recheck each nominated endpoint pair without cropping or the candidate prefilter."""
from pathlib import Path
import csv
import numpy as np
from continuation.patch_fill.neighbours.loader import verified
from continuation.patch_fill.neighbours.core import _measure

def check(root,rows):
    root=Path(root)
    for w in (69,70,71):
        target,a,b=(verified(root/'segments'/f'w{k:03}') for k in (w,w-1,w+1))
        for row in rows:
            if row['pair_available']!='True' or int(row['winding'])!=w:continue
            i,j=int(row['row']),int(row['column'])
            window=np.s_[i-2:i+3,j-30:j+31]
            ok=target.valid[window]
            trust=target.trusted[window]
            xyz=target.xyz[window]
            gaps,support,oppose=_measure(xyz[ok],a,b,2.399,host_diagonal=True)
            valid=ok.copy()
            valid[ok]=support&oppose&(gaps>=30).all(axis=1)
            valid&=trust
            for name,sign in [('left',-1),('right',1)]:
                d=next(k for k in range(4,30) if valid[:,30+sign*k].all() and valid[:,30+sign*(k+1)].all())
                assert d==int(row[name+'_offset']) and i==int(row[name+'_row']) and j+d*sign==int(row[name+'_column'])
                assert np.array_equal(xyz[2,30+d*sign],np.array([float(row[name+'_'+k]) for k in 'xyz']))
            assert ok[:,29-int(row['left_offset']):32+int(row['right_offset'])].all()
            print(row['place'],w,'full-span match',flush=True)
        del target,a,b

if __name__=='__main__':
    import sys
    with open(sys.argv[2],newline='') as f:rows=list(csv.DictReader(f))
    check(sys.argv[1],rows)
