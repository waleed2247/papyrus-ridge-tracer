"""Compare two locked path sets against the same public stations."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from catalog import catalog
from experiment import sha,assess
from trace import ribbon


def progress(q,mark):
    v=np.diff(q,axis=0)
    f=np.clip(np.sum((mark-q[:-1])*v,axis=1)/np.sum(v*v,axis=1),0,1)
    d=np.linalg.norm(q[:-1]+v*f[:,None]-mark,axis=1)
    i=np.argmin(d)
    return i+float(f[i])


def maximum(a,b,p):
    a,b=[x[:int(np.logical_and.accumulate((x>=0).all(1)).sum())].astype(float) for x in (a,b)]
    stop=max(progress(a,p),progress(b,p))
    if stop>min(len(a),len(b))-1:
        return np.inf
    # The norm of each linear difference is convex on a grid interval.
    i=int(np.floor(stop))
    diff=a[:i+1]-b[:i+1]
    peak=np.max(np.linalg.norm(diff,axis=1))
    if stop>i:
        d=diff[-1]*(i+1-stop)+(a[i+1]-b[i+1])*(stop-i)
        peak=max(peak,np.linalg.norm(d))
    return float(peak*2.399)


def compare(file,one,two,dest):
    g=catalog(file,'1451')
    original=json.loads((Path(__file__).parent/'lock.json').read_bytes())
    joint=json.loads((two/'lock.json').read_bytes())
    if original['pins']!=joint['ct']:
        raise ValueError('different CT data')
    rows=[]
    for i in range(1,21):
        key=f'1451-{i}'
        a=np.load(one/(key+'.npy'))
        b=np.load(two/(key+'.npy'))
        if sha(a)!=original['paths'][key] or sha(b)!=joint['paths'][key]:
            raise ValueError('incorrect route hash')
        first=assess(a[2],g[i],2.399)[0]
        second,d,e=assess(b[2],g[i],2.399)
        band=ribbon(b,'1451')
        check=assess(band[2],g[i],2.399)[0]
        margin=''
        final='open'
        if first==second==check and first!='open':
            margin=maximum(a[2],b[2],g[i][1 if first=='source' else 2])
            if margin<=48:
                final=first
            margin=round(margin,3)
        rows.append(dict(place=i,ct=first,ct_m7=second,source_um=d,other_um=e,
                         ribbon_columns=band.shape[1],peak_separation_um=margin,agreement=final))
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for key in ('file','one','two','dest'):
        ap.add_argument(key,type=Path)
    compare(**vars(ap.parse_args()))
