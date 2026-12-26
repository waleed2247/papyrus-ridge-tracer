"""Evaluator only. Export a single simulated annotation from each walk."""
from pathlib import Path
import sys
import csv
import numpy as np


def guides(source,target):
    with np.load(source,allow_pickle=False) as traces, Path(target).open('x') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['nr','x','y','z'])
        for i in range(1,len(traces.files)+1):
            p = traces[str(i)]
            s = np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]*.009362
            if s[-1]<1.5:
                raise ValueError('Guide unavailable')
            point = np.rint([np.interp(1.5,s,a) for a in p.T]).astype(int)
            w.writerow([i,*point])


if __name__=='__main__':
    guides(*sys.argv[1:])
