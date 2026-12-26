"""Strict scoring for completed pairs of readers. No estimated human times."""
import argparse
import json
from pathlib import Path
from pack import assignment
from rank import NAMES
from score import read_key

def check(ok,message):
    if not ok:
        raise ValueError(message)

def count(value):
    return type(value) is int and value>=0

def validate(log,block,reader):
    tag,tasks=assignment(block,reader)
    check(log['id']==tag and log['version']==1,'different assignment')
    check(len(log['rows'])==len(tasks)==20,'need all 20 trials')
    check(count(log['started']) and count(log['ended']),'timestamps')
    for r,t in zip(log['rows'],tasks):
        check(r['id']==t['id'] and r['arm']==t['arm'],'order or arm mismatch')
        check(r['choice'] in ('A','B','?'),'invalid answer')
        check(all(count(r[k]) for k in ['ms','hidden_ms','slices','toggles']),'invalid counters')
        check(r['ms']>=600 and r['hidden_ms']<=r['ms'],'invalid trial duration')
    check(log['ended']-log['started']==sum(r['ms'] for r in log['rows']),'inconsistent wall time')
    return tasks

def summarize(entries):
    out={}
    for arm in ('plain','cue'):
        rows=[r for r in entries if r['arm']==arm]
        n=len(rows)
        sec=sum(r['ms'] for r in rows)/1000
        ok=sum(r['outcome']=='correct' for r in rows)
        wrong=sum(r['outcome']=='wrong' for r in rows)
        out[arm]=dict(n=n,correct=ok,wrong=wrong,unsure=n-ok-wrong,
                      seconds=sec,hidden_seconds=sum(r['hidden_ms'] for r in rows)/1000,
                      correct_per_min=60*ok/sec,toggles=sum(r['toggles'] for r in rows),
                      slice_changes=sum(r['slices'] for r in rows))
    return out

def evaluate(records,answers):
    check(0<len(records)<=5,'expected 1 to 5 complete blocks')
    readers=set()
    data=[]
    individual={}
    for block,logs in sorted(records.items()):
        check(block in range(1,6) and len(logs)==2,'two readers per block')
        for i,(alias,log) in enumerate(logs,1):
            alias=alias.strip().casefold()
            check(alias and alias not in readers,'use unique anonymous reader codes')
            readers.add(alias)
            tasks=validate(log,block,i)
            rows=[]
            for t,r in zip(tasks,log['rows']):
                correct='AB'[NAMES.index(answers[t['key']])^int(t['swap'])]
                result='unsure' if r['choice']=='?' else 'correct' if r['choice']==correct else 'wrong'
                rows.append(dict(r,outcome=result))
            data+=rows
            individual[log['id']]=summarize(rows)
    s=summarize(data)
    goal=s['cue']['correct_per_min']>s['plain']['correct_per_min'] and s['cue']['wrong']<=s['plain']['wrong']
    return dict(blocks=sorted(records),status='full' if len(records)==5 else 'pilot',
                full_goal=goal if len(records)==5 else None,pooled=s,by_assignment=individual)

def score(key,pairs):
    records={}
    for b,r1,p1,r2,p2 in pairs:
        check(int(b) not in records,'duplicate block')
        records[int(b)]=[(r1,json.loads(Path(p1).read_text())),(r2,json.loads(Path(p2).read_text()))]
    return evaluate(records,read_key(key))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('key',type=Path)
    cli.add_argument('--pair',dest='pairs',nargs=5,action='append',required=True,
                     metavar=('BLOCK','CODE1','LOG1','CODE2','LOG2'))
    print(json.dumps(score(**vars(cli.parse_args())),indent=2))
