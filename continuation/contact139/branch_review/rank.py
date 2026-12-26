"""Build review queues from decisions and observable distances only."""
import argparse
import csv
import json
import re
from pathlib import Path
from hashlib import sha256

NAMES=('AndreasHad04','Abd Elilah')
FIELDS=('nr','goes with','um from the sheet','agreement within 1 mm')

def extract(source,dest):
    # The published comparison contains outcomes. Export only observable fields.
    rows=json.loads(source.read_text())['places']
    if len(rows)!=100 or {r['nr'] for r in rows}!={f'{i:03}' for i in range(1,101)}:
        raise ValueError('wrong cohort')
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n')
        w.writeheader()
        w.writerows({k:r[k] for k in FIELDS} for r in rows)

def parse(raw):
    d={k:int(v) for k,v in re.findall(r'(AndreasHad04|Abd Elilah)\s+(\d+)',raw)}
    if set(d)!=set(NAMES):
        raise ValueError('invalid distance record')
    return d

def rank(ours,observed):
    pairs={r['nr']:r for r in observed}
    if set(ours)!=set(pairs) or len(observed)!=len(pairs):
        raise ValueError('mismatched cases')
    records=[]
    for key,r in pairs.items():
        d=parse(r['um from the sheet'])
        agree=float(r['agreement within 1 mm'])
        if not 0<=agree<=1:
            raise ValueError('invalid agreement')
        pick=r['goes with']
        if pick not in (*NAMES,'none'):
            raise ValueError('unexpected call')
        q=ours[key]
        gap=max(d.values())-min(d.values())
        near=min(d.values())
        valid=pick!='none'
        # Positive evidence means the first named mark.
        support=q['evidence']*(1 if pick==NAMES[0] else -1) if valid else 0
        risk=round(-support+.5*min(1,near/42.13)-.5*min(1,gap/100)+(1-agree),6)
        extra=q['vote'] if q['strong'] else 'none'
        records.append(dict(id=key,decision=pick,ct=extra,combined=pick if valid else extra,
                            support=support,risk=risk,agreement=agree,gap_um=gap,nearest_um=near))
    return sorted(records,key=lambda x:x['id'])

def ordered(records,by='risk'):
    order={'risk':-1,'agreement':1,'gap_um':1,'nearest_um':-1}[by]
    return sorted((r for r in records if r['decision']!='none'),
                  key=lambda r:(order*r[by],sha256(('branch-v1/'+r['id']).encode()).hexdigest()))

def write(ours,observed,out):
    with observed.open() as f:
        records=rank(json.loads(ours.read_text()),list(csv.DictReader(f)))
    order={r['id']:i for i,r in enumerate(ordered(records),1)}
    with out.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['priority',*records[0]],lineterminator='\n')
        w.writeheader()
        for r in records:
            w.writerow(dict(priority=order.get(r['id'],''),**r))
    print('queue',sha256(out.read_bytes()).hexdigest())

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(required=True)
    for fun,names in [(extract,'source dest'),(write,'ours observed out')]:
        a=sub.add_parser(fun.__name__)
        a.set_defaults(fun=fun)
        for k in names.split():
            a.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    args.pop('fun')(**args)
