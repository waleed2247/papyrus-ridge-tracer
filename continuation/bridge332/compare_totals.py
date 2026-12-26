"""Paired outcomes. Cluster results by reference line, without assuming independence."""
from pathlib import Path
import csv
import sys
import numpy as np

def report(path,method):
    rows=list(csv.DictReader(path.open()))
    assert len(rows)==102 and len(set(r['site'] for r in rows))==102
    assert sorted({r['site'][:3] for r in rows})==[f'L{i:02}' for i in range(1,52)]
    def counts(m):
        return np.array([int(r[m+'_extra']) for r in rows])
    def differences(d):
        return tuple(int(np.sum(op(d,0))) for op in [np.greater,np.equal,np.less])
    for m in (k[:-6] for k in rows[0] if k.endswith('_extra')):
        e=counts(m)
        d=e-counts(method)
        groups=[sum(x for r,x in zip(rows,d) if r['site'][:3]==line) for line in sorted({r['site'][:3] for r in rows})]
        print(m,'extra',e.sum(),'total',len(e)*5+e.sum(),'unresolved',sum(int(r[m+'_unresolved']) for r in rows),
              'windows W/T/L',differences(d),'lines W/T/L',differences(np.array(groups)))

if __name__=='__main__':
    report(Path(sys.argv[1]),sys.argv[2])
