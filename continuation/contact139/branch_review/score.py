"""Compare the locked queue to OneSheet's separate fibre key."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import csv
from scipy.stats import hypergeom
from rank import rank,ordered,NAMES
from lock import verify

KEY='7796633071915b3a8bf6442d575baf29fa4a09056ae4efcf37f3aa6bb9b18c98'

def read_key(path):
    if sha256(path.read_bytes()).hexdigest()!=KEY:
        raise ValueError('expected the published OneSheet key')
    truth={row['nr']:row['right'] for row in json.loads(path.read_text())}
    if len(truth)!=100 or not set(truth.values())<=set(NAMES):
        raise ValueError('unexpected outcomes')
    return truth

def compare(records,truth):
    def incorrect(r):
        return int(r['decision']!=truth[r['id']])
    out={}
    for arm in ['decision','ct','combined']:
        n=sum(r[arm]!='none' for r in records)
        ok=sum(r[arm]==truth[r['id']] for r in records)
        out[arm]=dict(correct=ok,wrong=n-ok,open=len(records)-n)
    n=len(ordered(records))
    wrong=out['decision']['wrong']
    if not n:
        raise ValueError('no accepted decisions')
    for method in ['risk','agreement','gap_um','nearest_um']:
        queue=ordered(records,method)
        k=min(20,len(queue))
        hits=sum(map(incorrect,queue[:k]))
        out[method]=dict(reviewed=k,errors_found=hits,correct_reviewed=k-hits,
                         errors_missed=wrong-hits,
                         error_ranks=[i for i,r in enumerate(queue,1) if incorrect(r)])
    out['uniform_expected']=k*wrong/n
    out['uniform_tail']=float(hypergeom.sf(out['risk']['errors_found']-1,n,wrong,k))
    out['primary']=out['risk']['errors_found']>max(out['uniform_expected'],
        *(out[x]['errors_found'] for x in ['agreement','gap_um','nearest_um']))
    out['secondary']=(out['combined']['correct']-out['decision']['correct']>=5 and
                      out['combined']['wrong']-wrong<=1)
    return out

def score(folder,key):
    verify(folder)
    ours=json.loads((folder/'ct.json').read_text())
    with (folder/'observed.csv').open() as f:
        records=rank(ours,list(csv.DictReader(f)))
    with (folder/'queue.csv').open() as f:
        queued=list(csv.DictReader(f))
    if ([x['id'] for x in sorted((v for v in queued if v['priority']),key=lambda v:int(v['priority']))]
        !=[r['id'] for r in ordered(records)]):
        raise ValueError('order differs')
    return compare(records,read_key(key))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('key',type=Path)
    print(json.dumps(score(**vars(parser.parse_args())),indent=2))
