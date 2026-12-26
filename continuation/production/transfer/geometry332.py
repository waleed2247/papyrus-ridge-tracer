"""Check the registered pairs with a second, global closest-triangle search."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import binary_propagation

from prepare332 import SPACING, references, upstream
from score332 import load_pair,truth

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from crop_check import global_errors, full_quads


def compare(work,up,inputs,scores):
    upstream(up)
    import torch
    torch.set_num_threads(1)
    with (scores/'counts.csv').open(newline='') as f:
        counts={(r['case'],r['method']):r for r in csv.DictReader(f)}
    with np.load(scores/'masks.npz',allow_pickle=False) as masks:
        for item,grid in references(work):
            name=item['case']
            p,n,v,s,weights=truth(grid)
            status,_,base,edit,_=load_pair(inputs/name,grid)
            if status=='gp_failed':
                raise ValueError('cannot check missing GrowPatch output')
            for j,(method,q) in enumerate((('growpatch',base),('smooth',edit))):
                within=v&((q>=p.min((0,1))-100)&(q<=p.max((0,1))+100)).all(-1)
                depth,seen=global_errors(q,within,p[:,40:],n[:,40:])
                bad=~seen|(abs(depth)>=SPACING/2)
                credit=np.where(seen,((SPACING/2-abs(depth))/(SPACING/2-2)).clip(0,1),0.)
                score=round(100*round(float(credit.mean()),4),2)
                valid=full_quads(~bad)
                start=np.zeros_like(valid)
                start[:,0]=valid[:,0]
                joined=binary_propagation(start,mask=valid)
                area=round(float(weights[joined].sum()),9)
                original=counts[name,method]
                label=masks[name][j]
                if (np.count_nonzero(label)!=int(original['bad']) or
                        (label==2).sum()!=int(original['uncovered'])):
                    raise ValueError('corrupt maps')
                yield dict(case=name,method=method,
                    pass_fail_changes=int((bad!=(label!=0)).sum()),
                    coverage_changes=int((seen!=(label!=2)).sum()),
                    score_change=round(score-float(original['score']),2),
                    area_change_mm2=round(area-float(original['connected_mm2']),9))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('work','up','inputs','scores'):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    values=list(compare(a.work,a.up,a.inputs,a.scores))
    if len(values)!=106:
        raise ValueError('incomplete pairs')
    writer=csv.DictWriter(sys.stdout,fieldnames=values[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(values)
