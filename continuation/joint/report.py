"""Check score and refusal accounting. Optionally rebuild the three locked examples."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
from hashlib import sha256
import re

METHODS = ('pilot','wide','uncoupled','joint')
GROUPS = {'g':24,'a45':5,'a55':5,'n':32,'l':32}
HERE = Path(__file__).resolve().parent
EXT = HERE.parent/'fibers/coverage/rescue/external'


def load(path):
    with path.open(newline='') as f:
        data = list(csv.DictReader(f))
    if len(data)!=98 or len({d['patch'] for d in data})!=98:
        raise ValueError('incomplete or duplicate rows')
    return data


def check(folder):
    table = load(folder/'results.csv')
    pred = load(folder/'predictions.csv')
    groups = {g:[] for g in GROUPS}
    for r,p in zip(table, pred, strict=True):
        if (r['group'],r['patch'])!=(p['group'],p['patch']):
            raise ValueError('row mismatch')
        groups[r['group']].append(r)
        for m in METHODS:
            if not re.fullmatch('[a-f0-9]{64}',p[m]):
                raise ValueError('bad hash')
            col = m+'_refused'
            if m!='pilot' and (r[col] not in ('0','1') or p[col]!=r[col] or
                              (r[col]=='1' and p[m]!=p['pilot'])):
                raise ValueError('refusal mismatch')
            for k in ('uncovered','distant','wrong','failed'):
                key = m+'_'+k
                r[key]=int(r[key])
                if not 0<=r[key]<=1600 or (m!='pilot' and r[col]=='1' and r[key]!=r['pilot_'+k]):
                    raise ValueError('bad count')
            if (r[m+'_wrong'] != r[m+'_uncovered']+r[m+'_distant'] or
                    r[m+'_failed']!=int(r[m+'_wrong']>160)):
                raise ValueError('inconsistent tally')
    for g,suffix in zip(GROUPS,('_graph','45','55','_next','_lower'),strict=True):
        if len(groups[g])!=GROUPS[g]:
            raise ValueError('wrong group size')
        with (EXT/('scores'+suffix+'.csv')).open() as f:
            for r,b in zip(groups[g],csv.DictReader(f),strict=True):
                if r['patch']!=b['patch'] or any(r['pilot_'+k]!=int(b[k]) for k in ('uncovered','distant')):
                    raise ValueError('different pilot')
    test = [r for r in table if r['group']!='g']
    for tag, batch in [*groups.items(), ('comparison',test)]:
        print(tag, len(batch), 'cases')
        for mode in METHODS:
            def total(key):
                return sum(d[mode+'_'+key] for d in batch)
            delta = [d[mode+'_wrong']-d['pilot_wrong'] for d in batch]
            flips = [d[mode+'_failed']-d['pilot_failed'] for d in batch]
            print(mode, *(total(k) for k in ('uncovered','distant','wrong','failed')),
                  'better/tied/worse',sum(v<0 for v in delta),delta.count(0),sum(v>0 for v in delta),
                  'rescued/lost',flips.count(-1),flips.count(1),
                  'refused',sum(d.get(mode+'_refused')=='1' for d in batch))
    refused=[d for d in test if d['joint_refused']=='1']
    def n(k):
        return sum(d[k] for d in test)
    print('joint worst bound', n('joint_wrong')+sum(1600-d['joint_wrong'] for d in refused),
          n('joint_failed')+sum(1-d['joint_failed'] for d in refused))
    print('fallback target met',100*n('joint_wrong')<=85*n('pilot_wrong')
          and n('joint_failed')<=n('pilot_failed'))
    print('coupling helped',n('joint_wrong')<n('uncoupled_wrong'))
    test.sort(key=lambda d:(d['joint_wrong']-d['pilot_wrong'],d['patch']))
    choice = [test[0], test[(len(test)-1)//2], test[-1]]
    for r in choice:
        print(r['patch'],r['pilot_wrong'],r['joint_wrong'])
    return choice, {r['patch']:r for r in pred}


def figures(folder, work, selected, pins):
    import numpy as np
    from plate import plate
    for r in selected:
        tag = dict(a45='4500',a55='5500',n='_next',l='_lower')[r['group']]
        ct = json.loads((EXT/('ct'+tag+'.json')).read_bytes())
        case = r['patch']
        with np.load(work/r['group']/case/'arrays.npz') as source, np.load(folder/(case+'.npz')) as f:
            old,new = f['pilot'],f['joint']
            for v,k in ((old,'pilot'),(new,'joint')):
                if sha256(v.tobytes()).hexdigest()!=pins[case][k]:
                    raise ValueError('different mesh')
            names = dict(a45='atlas4500',a55='atlas5500',n='next5500',l='next4500')
            with (EXT/(names[r['group']]+'.csv')).open() as ref:
                row, = [x for x in csv.DictReader(ref) if x['case']==case]
            if sha256(source['P'].tobytes()).hexdigest()!=row['digest']:
                raise ValueError('different reference')
            plate(case,source['P'],old,new,work/'ct',folder/(case+'.svg'),pins=ct)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=HERE)
    parser.add_argument('--figures',type=Path,metavar='WORK')
    a=parser.parse_args()
    chosen,pins=check(a.folder)
    if a.figures:
        figures(a.folder,a.figures,chosen,pins)
