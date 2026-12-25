"""Post hoc review experiment. Choose one complete window per eligible depth band."""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np

SIDE = 8


def counts(mask):
    # Group transverse rows within each band of eight outward columns.
    n = len(mask)//SIDE
    return mask.reshape(n,SIDE,n,SIDE).sum(axis=(1,3)).T


def minimum_windows(candidates,signal):
    """Identify every tied minimum using support alone, without benchmark labels."""
    costs=np.where(candidates,counts(signal),SIDE**2+1)
    return candidates & (costs==costs.min(axis=1,keepdims=True))


def experiment(valid, local2, presence, wrong):
    s = wrong.shape
    if (len(s)!=2 or s[0]!=s[1] or s[0]%SIDE or local2.shape!=s or
            any(x.dtype!=bool or x.shape!=s for x in (valid,presence,wrong)) or
            not np.all(local2>=0)):
        raise ValueError('Expected square target maps and nonnegative squared distances')
    full = counts(valid)==SIDE**2
    candidates = full & (full.sum(axis=1,keepdims=True)>=2)
    bands = candidates.any(axis=1)
    flagged = counts(wrong)
    row = dict(target_cells=wrong.size,wrong_cells=int(wrong.sum()),bands=len(bands),
               eligible_bands=int(bands.sum()),incomplete_windows=int((~full).sum()),
               single_windows=int((full.sum(axis=1)==1).sum()),
               eligible_windows=int(candidates.sum()),
               eligible_wrong=int(flagged[candidates].sum()),review_cells=int(bands.sum())*SIDE**2)
    if not bands.any():
        raise ValueError('No eligible depth bands')
    for name,signal in [('local',local2<=6**2),('presence',presence),('random',np.zeros(s,bool))]:
        # A tie across m windows assigns each 1/m probability. The flat
        # random signal gives every eligible window in a band the same probability.
        picks=minimum_windows(candidates,signal)
        number=picks.sum(axis=1)[bands]
        expected=((picks*flagged).sum(axis=1)[bands]/number).sum()
        row[name+'_tie_bands']=int((number>1).sum())
        row[name+'_expected_wrong']=round(float(expected),8)
        row[name+'_review_wrong_pct']=round(float(expected)/row['review_cells']*100,6)
    return row


def evaluate(folder, labels):
    with Path(__file__).with_name('wrong_cells.csv').open() as f:
        audits=list(csv.DictReader(f))
    if len({r['case'] for r in audits})!=28 or len(audits)!=28:
        raise ValueError('Expected the complete set of 28 local error maps')
    rows=[]
    per_geometry={}
    for r in audits:
        name=r['case']
        n=int(r['size'])
        wrong=np.load(labels/(name+'.npy'),allow_pickle=False)
        if wrong.shape!=(n,n) or hashlib.sha256(wrong.tobytes()).hexdigest()!=r['mask_sha256']:
            raise ValueError('Mismatch with the stored cell labels on '+name)
        with np.load(folder/(name+'.npz'),allow_pickle=False) as a:
            geometry=str(a['geometry_sha256'])
            stats=experiment(a['valid'],a['local2'],a['presence'],wrong)
        row=dict(case=name,size=n,unique_representative=0,**stats)
        rows.append(row)
        per_geometry.setdefault(geometry,[]).append(row)
    if len(per_geometry)!=24:
        raise ValueError('Expected 24 distinct proposals')
    for group in per_geometry.values():
        # Match the duplicate handling in compare.py.
        representative=min(group,key=lambda r:int(r['case'].split('_k')[-1].split('_')[0]))
        representative['unique_representative']=1
    return rows


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('maps','labels','out'):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    results=evaluate(a.maps,a.labels)
    with a.out.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
