"""Predict first, verify the locked XYZ bytes before comparing the named points."""
import argparse,csv,json
from hashlib import sha256
from pathlib import Path
import numpy as np

from catalog import fixtures,catalog,PITCH,SCALE
from slabs import slab
from trace import predict,ribbon


def sha(a):
    return sha256(a.astype('<f4',copy=False).tobytes()).hexdigest()


def run(data,cache,out):
    out.mkdir()
    buf=(cache/'pins.json').read_bytes()
    pins=json.loads(buf)
    lock={'pins':sha256(buf).hexdigest(),'paths':{}}
    for s,i,p,b in fixtures(data):
        key=f'{s}-{i}'
        region=slab(cache,pins,s,p,b)
        q=predict(region,p,b,s)
        if not np.allclose(q[2,0],p,rtol=0,atol=.002):
            raise ValueError('moved seed')
        lock['paths'][key]=sha(q)
        np.save(out/(key+'.npy'),q)
        print(key,'computed',flush=True)
    (out/'lock.json').write_text(json.dumps(lock,sort_keys=True,indent=1)+'\n')


def distance(q,pt,pitch):
    q=q.astype(float)
    if len(q)<2:
        return np.inf
    v=np.diff(q,axis=0)
    f=np.clip(np.sum((pt-q[:-1])*v,axis=1)/np.sum(v*v,axis=1),0.,1.)
    return float(np.min(np.linalg.norm(q[:-1]+v*f[:,None]-pt,axis=1))*pitch)


def assess(q,marks,pitch):
    # Check precisely the connected prefix of one path.
    q=q[:int(np.logical_and.accumulate((q>=0).all(1)).sum())]
    a,b=[distance(q,m,pitch) for m in marks[1:]]
    answer='open'
    if a<=48 and 2*a<b:
        answer='source'
    if b<=48 and 2*b<a:
        answer='other'
    return answer,round(a,3),round(b,3)


def evaluate(data,out,lock,destination):
    locked=json.loads(lock.read_bytes())['paths']
    g={s:catalog(data/(s+'.csv'),s) for s in PITCH}
    paths={}
    for s,i,p,b in fixtures(data):
        key=f'{s}-{i}'
        q=np.load(out/(key+'.npy'),allow_pickle=False)
        if (q.shape!=(5,193,3) or q.dtype!=np.dtype('<f4') or sha(q)!=locked[key]
                or not np.allclose(q[2,0],p,rtol=0,atol=.002)):
            raise ValueError('prediction mismatch')
        paths[s,i]=q
    if len(paths)!=len(locked) or len(paths)!=44:
        raise ValueError('case inventory')
    rows=[]
    for (s,i),q in paths.items():
        marks=g[s][i]
        center,a,b=assess(q[2],marks,PITCH[s])
        patch=ribbon(q,s)
        band,_,_=assess(patch[2],marks,PITCH[s])
        # Other rows vote on lateral geometry in the same XY projection.
        votes=[]
        for line in q:
            copy=line.copy()
            copy[:,2]=marks[0,2]
            votes.append(assess(copy,marks,PITCH[s])[0])
        supported=center if center!='open' and votes.count(center)>=4 and band==center else 'open'
        rows.append(dict(scroll=s,place=i,center=center,source_um=a,other_um=b,
                         votes_source=votes.count('source'),votes_other=votes.count('other'),
                         ribbon_columns=patch.shape[1],supported=supported))
    with destination.open('x',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(required=True)
    for fn,fields in ((run,'data cache out'),(evaluate,'data out lock destination')):
        p=sub.add_parser(fn.__name__)
        for key in fields.split():
            p.add_argument(key,type=Path)
        p.set_defaults(fn=fn)
    kwargs=vars(parser.parse_args())
    kwargs.pop('fn')(**kwargs)
