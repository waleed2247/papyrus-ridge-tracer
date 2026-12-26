"""Recompute request curves from pinned decisions and masked area tables. No CT read."""
from argparse import ArgumentParser
from pathlib import Path
from math import isfinite
from policy import HERE, MODES, CONDITIONS, load, write, action


def inventory(size):
    tests=load(HERE/('new43.csv' if size==43 else 'prior98.csv'))
    table={r['patch']:r for r in tests}
    q=load(HERE/f'queue{size}.csv')
    if len(table)!=len(tests) or len(q)!=size or len({r['patch'] for r in q})!=size:
        raise ValueError('incomplete tables')
    if size==43:
        expected={r['case'] for r in load(HERE/'fresh.csv')}
    else:
        expected={r['patch'] for r in load(HERE.parent/'predictions.csv')
                  if (r['group']=='g')==(size==24)}
    if {r['patch'] for r in q}!=expected:
        raise ValueError('incorrect queue')
    for key in ('peak','priority'):
        ordered=sorted(q,key=lambda x:(-float(x[key]),x['patch']))
        if any(int(r[key+'_rank'])!=j for j,r in enumerate(ordered,1)):
            raise ValueError('invalid ordering')
    result=[]
    for item in q:
        r=table[item['patch']]
        if item['group']!=r['group'] or not 0<float(r['eligible'])<100:
            raise ValueError('invalid row')
        for m in MODES:
            if not 0<=float(r[m+'_area'])<=float(r['eligible']) or not 0<=int(r[m+'_bad'])<=1479:
                raise ValueError('invalid method')
        result.append({**r,**item})
    return result


def picked(r,condition,guard):
    d={m:float(r[condition+'_'+m+'_distance']) for m in MODES}
    return action(d,guard)


def summarize(records,choices):
    if len(records)!=len(choices):
        raise ValueError('number of choices differs')
    area=bad=failed=better=worse=fixed=lost=swaps=0
    seconds=abstain=0
    for r,m in zip(records,choices,strict=True):
        if m is not None:
            seconds+=float(r.get('elapsed_seconds',0))
            abstain+=r.get('status')=='ambiguous'
        mode=m or 'wide'
        a=float(r[mode+'_area'])
        b=int(r[mode+'_bad'])
        orig=float(r['wide_area'])
        prior=int(r['wide_bad'])
        area+=a
        bad+=b
        failed+=b>=148
        better+=a>orig
        worse+=a<orig
        fixed+=prior>=148 and b<148
        lost+=prior<148 and b>=148
        swaps+=mode!='wide'
    return dict(area=round(area,9),bad=bad,failed=failed,more=better,less=worse,
                fixed=fixed,lost=lost,switches=swaps,abstain=abstain,seconds=round(seconds,3))


def curve(records,answers):
    n=len(records)
    base=summarize(records,[None]*n)
    full=summarize(records,answers)
    res=[]
    for k in range(n+1):
        for key in ('priority','peak'):
            modes=[m if int(r[key+'_rank'])<=k else None for r,m in zip(records,answers,strict=True)]
            res.append(dict(order=key,requests=k,**summarize(records,modes)))
        res.append(dict(order='random_mean',requests=k,
                        **{key:round(v+(full[key]-v)*k/n,9) for key,v in base.items()}))
    return res


def compare(size):
    records=inventory(size)
    n=len(records)
    summary=[]
    allrows=[]
    for cond in CONDITIONS:
        for guard in (True,False):
            answers=[picked(r,cond,guard) for r in records]
            c=curve(records,answers)
            index={(r['requests'],r['order']):r for r in c}
            base=index[(0,'priority')]
            half=index[(n//2,'priority')]
            full=index[(n,'priority')]
            passed=(half['area']>base['area'] and half['area']>=full['area']
                    and half['failed']<=min(base['failed'],full['failed']))
            label=dict(size=n,condition=cond,rule='margin' if guard else 'nearest')
            for row in c:
                allrows.append({**label,**row})
            for k,key in ((0,'priority'),(n//2,'priority'),(n//2,'peak'),
                          (n//2,'random_mean'),(n,'priority')):
                summary.append({**label,**index[k,key]})
            print(n,cond,label['rule'],'pass',passed,'area / fails (0,half,all)',
                  [(round(t['area'],4),t['failed']) for t in (base,half,full)])
    print('eligible',round(sum(float(t['eligible']) for t in records),6),'mm^2')
    return summary, allrows


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path)
    a=p.parse_args()
    a.dest.mkdir()
    result=[]
    for size in (43,74,24):
        rows,details=compare(size)
        write(a.dest/f'curves{size}.csv',details)
        result+=rows
    write(a.dest/'summary.csv',result)
