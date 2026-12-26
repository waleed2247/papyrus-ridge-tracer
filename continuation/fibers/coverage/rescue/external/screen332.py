"""Evaluate the frozen rule without access to withheld labels. Record all vertex states."""
import argparse
from collections import Counter,defaultdict
import csv
from pathlib import Path
import sys

import numpy as np
import tifffile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from frozen import Evidence
from predict332 import digest,save
import track_overlay


def index(path):
    with path.open() as f:
        records=list(csv.DictReader(f))
    out={r['patch']:r for r in records}
    if not records or len(records)!=len(out):
        raise ValueError('Invalid patch inventory')
    return out


def run(pred,band,source,out):
    cut=index(pred/'cutter.csv')
    ids=index(pred/'predictions.csv')
    if cut.keys()!=ids.keys():
        raise ValueError('Mismatched cutter run')
    for p in ids:
        t=np.stack([tifffile.imread(pred/'patches'/p/(k+'.tif')) for k in 'xyz'],-1)
        if t.shape!=(10,20,3) or digest(t.astype('<f4').tobytes())!=ids[p]['sampled_sha256']:
            raise ValueError('Different patch coordinates')
    link=track_overlay.upstream(source)
    # Keep caches and patches in separate read-only directories.
    class Layout:
        def __truediv__(self,k):
            return (band if k=='windings' else pred)/k
    rows,summary=track_overlay.replay(link,Layout(),band/'axis.json')
    vertices=defaultdict(list)
    for row in rows:
        vertices[row[0]].append(row)
    if set(vertices)!=set(cut):
        raise ValueError('Winding patch set mismatch')
    output=[]
    for patch,majority_share,winner,passed,seen in summary:
        r=cut[patch]
        items=vertices[patch]
        if len(items)!=int(r['vertices']) or r['border']!='3':
            raise ValueError('Inconsistent cutter grid')
        def counts(region):
            if not r[region+'_kept']:
                return None
            return (int(r[region+'_kept']),int(r[region+'_quads']))
        top=sum(x[3]=='agree' for x in items)
        status=Evidence(len(items),counts('full'),counts('growth'),(top,int(seen)),bool(int(r['refused']))).evaluate()
        if status['winding']==bool(passed) or status['full']!=(r['full_decision']!='pass'):
            raise ValueError('Original check mismatch')
        if not status['complete'] and status['review'] is None:
            raise ValueError('Report unresolved decision explicitly')
        states=''.join({'agree':'A','dissent':'D','miss':'.','outside':'X'}[x[3]] for x in items)
        split={}
        for tag,b in [('start',False),('growth',True)]:
            hit=Counter(v[4] for v in items if (v[2]>=10)==b and v[4]!='')
            n=sum(hit.values())
            lead=min(hit,key=lambda k:(-hit[k],k),default='')
            split[tag+'_seen']=n
            split[tag+'_lead']=lead
            split[tag+'_top']=hit[lead]
        output.append(dict(**r,seen=seen,top=top,leader=winner if seen else '',agreement=majority_share,
                           **split,**{k:int(v) if v is not None else '' for k,v in status.items()},states=states))
    save(out,output)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('pred','band','source','out'):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    run(a.pred,a.band,a.source,a.out)
