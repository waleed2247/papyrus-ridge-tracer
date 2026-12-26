"""Assemble the two comparisons. Check the published arithmetic with only Python."""
import argparse
import csv
from decimal import Decimal as D
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
TRIALS={'full':'ABCDEFGH','strip':'ACD'}


def check(test,message):
    if not test:
        raise ValueError(message)


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def write(path,rows):
    with path.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def summarize(group,rows):
    full=group=='full'
    trials=TRIALS[group]
    arms=['growpatch','smooth','selective']+([] if full else ['blend','original'])
    lookup={(r['surface'],r['method']):r for r in rows}
    check(len(lookup)==len(rows)==len(trials)*len(arms),'inventory')
    def totals(arm,key):
        return sum(D(lookup[t,arm][key]) for t in trials)
    output=[]
    for arm in arms:
        worse=new=win=0
        for t in trials:
            r,b=lookup[t,arm],lookup[t,'growpatch']
            check(r['total_mm2']==b['total_mm2'] and
                  0<=D(r['connected_mm2'])<=D(r['passing_mm2'])<=D(r['total_mm2']),'areas')
            n=102400 if full else 5120
            check(int(r['sites'])==n and 0<=int(r['uncovered'])<=int(r['bad'])<=n
                  and int(r['failed'])==int(int(r['bad'])*10>n),'error count')
            check(int(r['bad'])==int(b['bad'])-int(r['fixed'])+int(r['damaged']),'paired flips')
            check(int(r['blocks'])<= (64 if full else 8),'block inventory')
            if full and arm=='selective':
                check(int(r['blocks'])<=16,'budget')
            if arm!='original':
                check(r['upsample']==b['upsample'],'different grid')
            worse+=int(r['bad'])>int(b['bad'])
            new+=int(r['failed'])>int(b['failed'])
            win+=int(r['bad'])<int(b['bad'])
        delta=totals(arm,'connected_mm2')-totals('growpatch','connected_mm2')
        touched=totals(arm,'blocks')
        record=dict(group=group,method=arm,windows=len(trials),better=win,worse=worse,new_failures=new)
        for key in ('sites','bad','failed','fixed','damaged','connected_mm2','blocks','seconds'):
            record[key]=totals(arm,key)
        record.update(gain_mm2=delta,gain_per_block=round(delta/touched,6) if touched else '')
        output.append(record)
    for control in ['growpatch','smooth']+([] if full else ['blend']):
        a=totals('selective','connected_mm2')
        b=totals(control,'connected_mm2')
        passed=(a>b and totals('selective','bad')<totals(control,'bad') and
                all(int(lookup[t,'selective']['failed'])<=int(lookup[t,control]['failed']) for t in trials))
        print(group,'selective vs',control,'area delta',a-b,'seconds per hour at equality',
              round(3600*(a/b-1),3) if b else 'undefined','meets pair criterion' if passed else 'misses pair criterion')
    return output


def assemble(pred,out):
    import numpy as np
    out.mkdir()
    totals=[]
    support={}
    detail={}
    pair=[]
    for group,trials in TRIALS.items():
        rows=[]
        for t in trials:
            folder=pred/(('score' if group=='full' else 'sstrip')+t)
            part=read(folder/'scores.csv')
            audit=json.loads((pred/(group+t)/'audit.json').read_bytes())
            pick=np.asarray(audit['selected'],bool)
            check(pick.shape==((8,8) if group=='full' else (1,8)) and
                  pick.sum()<=pick.size//4,'selection budget')
            with np.load(folder/'maps.npz') as data:
                b=data['growpatch']
                a=data['selective']
                for r in part:
                    z=data[r['method']]
                    check(r['surface']==t and z.shape==b.shape and z.dtype==bool and
                          int(r['fixed'])==(b&~z).sum() and int(r['damaged'])==(z&~b).sum()
                          and z.sum()==int(r['bad']),'labels')
                if group=='strip':
                    u=data['blend']
                    pair.append(dict(surface=t,fixed=int((u&~a).sum()),damaged=int((a&~u).sum())))
            delta=(b.astype(int)-a).reshape(*((8,40,8,40) if group=='full' else (1,16,8,40))).sum((1,3))
            rec=dict(selected=pick.astype(int).tolist(),selected_count=int(pick.sum()),
                     error_reduction_by_reference_block=delta.tolist(),calibration=audit['bias'],
                     max_shift=audit['max_shift'],guard_iterations=audit['guard_iterations'])
            if group=='strip':
                root=pred/('blend'+t)
                rec['blend']=json.loads((root/'report.json').read_bytes())
                for hashes in (audit['m7'],json.loads((root/'support.json').read_bytes())):
                    for k,v in hashes.items():
                        check(support.setdefault(k,v)==v,'different foreground')
            detail[group+t]=rec
            rows.extend(part)
        write(out/(group+'.csv'),rows)
        totals.extend(summarize(group,rows))
    write(out/'versus_blend.csv',pair)
    write(out/'summary.csv',totals)
    for file,data in [('details',detail),('strip_support',support)]:
        (out/(file+'.json')).write_text(json.dumps(data,indent=1,sort_keys=True,allow_nan=False)+'\n')


def verify(out):
    rows=[]
    for group in TRIALS:
        rows.extend(summarize(group,read(out/(group+'.csv'))))
    check([{k:str(v) for k,v in r.items()} for r in rows]==read(out/'summary.csv'),'summary')
    detail=json.loads((out/'details.json').read_bytes())
    for group,trials in TRIALS.items():
        sums={(r['surface'],r['method']):int(r['bad']) for r in read(out/(group+'.csv'))}
        for t in trials:
            rec=detail[group+t]
            check(sum(map(sum,rec['error_reduction_by_reference_block']))==
                  sums[t,'growpatch']-sums[t,'selective'],'block count')
            check(sum(map(sum,rec['selected']))==rec['selected_count']<=
                  (16 if group=='full' else 2),'block limit')
    pair=read(out/'versus_blend.csv')
    check([r['surface'] for r in pair]==list('ACD'),'pair inventory')
    for r in pair:
        t=r['surface']
        check(int(r['fixed'])-int(r['damaged'])==sums[t,'blend']-sums[t,'selective'],'blend flips')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pred',type=Path)
    p.add_argument('--out',type=Path,default=HERE/'results')
    a=p.parse_args()
    if a.pred:
        assemble(a.pred,a.out)
    verify(a.out)
