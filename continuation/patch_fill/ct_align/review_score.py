"""Local aggregate of a COMPLETE response. Never prints participant notes or clicks."""
import json
from hashlib import sha256
from base64 import b64decode
from collections import Counter
from pathlib import Path
import sys
from draw_new import SCROLLS
from review_draw import select

RATINGS=('follows','edge','off','switch','unknown')
SLICES=('2','3','4')


def summary(group):
    result={'n':len(group)}
    scores={}
    for method in ('base','aligned'):
        freq=Counter(t for r in group for t in r[method])
        result[method]={k:freq[k] for k in RATINGS}
        scores[method]=[r[method].count('follows') for r in group]
    diff=[a-b for a,b in zip(scores['aligned'],scores['base'])]
    result.update(wins=sum(v>0 for v in diff),ties=diff.count(0),losses=sum(v<0 for v in diff))
    result['first_look']={k:sum(r['boundary']==k for r in group) for k in ['credible','suspect','unknown']}
    for method in scores:
        result[method]['off_or_switch']=sum(result[method][k] for k in ('off','switch'))
    return result


def score(run,seedfile,html,response,*,replicate=False):
    secret=select(run,seedfile.read_bytes(),replicate=replicate)
    metadata=json.loads((run/'diagnostics.json').read_text())
    data=json.loads(html.read_text().split('const DATA=',1)[1].split(';\n',1)[0])
    if not replicate and sha256(html.read_bytes()).hexdigest()!='5c7d2bfe96035de572c07c6605c33e749af7a1be911ca6d7395af228d802d266':
        raise ValueError('use the exact issued HTML for the original pilot')
    if len(data['items'])!=14 or sha256(json.dumps(data['items'],separators=(',',':')).encode()).hexdigest()!=data['set']:
        raise ValueError('changed review packet')
    for item in data['items']:
        if len(item['src'])!=5:raise ValueError('wrong number of slices')
        for name in item['src']:
            raw=b64decode(data['bank'][name].split(',',1)[1],validate=True)
            if sha256(raw).hexdigest()[:20]!=name:raise ValueError('changed image')
    d=json.loads(response.read_text())
    if d['kind']!='internal-masked-CT' or d['study']!='rim-review-v2' or d['packet']!=data['set'] or len(d['responses'])!=14:
        raise ValueError('wrong study')
    first={}
    repeats=[]
    for k,r in enumerate(d['responses']):
        q=secret[k]
        loc=q['case']
        step=-1 if q['swap'] else 1
        order=['base','aligned'][::step]
        item=data['items'][k]
        if (r['index']!=item['record'] or r['index']['case']!=loc or
            r['index']['sha256_7x7x3_le_float32']!=q['hashes'][::step] or
            item['lines']!=q['paths'][::step] or item['ends']!=q['ends'] or
            not (r['saved'] is True and r['locked'] is True) or len(r['seen'])!=3 or
            not all({2,3,4}<=set(s) for s in r['seen']) or r['boundary'] not in ('credible','suspect','unknown')
            or r['before'] not in ('clear','ambiguous','unknown')):
            raise ValueError('invalid or incomplete response')
        entry=dict(sc=q['sc'],before=r['before'],boundary=r['boundary'],
                   flagged=bool(metadata[loc]['flags']),rim=bool(metadata[loc]['rim_flags']))
        for arm,method in zip('ab',order):
            entry[method]=[r[arm][j] for j in SLICES]
            if not all(x in RATINGS for x in entry[method]):raise ValueError('invalid rating')
        if loc in first:
            old=first[loc]
            repeats.append(dict(before=old['before']==entry['before'],
                boundary=old['boundary']==entry['boundary'],
                exact=sum(a==b for m in order for a,b in zip(old[m],entry[m]))))
        else:
            first[loc]=entry
    if len(repeats)!=2 or len(first)!=12:raise ValueError('wrong repeats')
    rows=list(first.values())
    total=summary(rows)
    result=dict(study='replicate' if replicate else 'original',packet=data['set'],primary=total,repeat_checks=repeats,
        pilot_target=total['wins']>total['losses'] and total['aligned']['off_or_switch']<=total['base']['off_or_switch'])
    for sc in SCROLLS:result[sc]=summary([r for r in rows if r['sc']==sc])
    for k in ('flagged','rim'):
        for v in [False,True]:
            result[k+'_'+str(v)]=summary([r for r in rows if r[k]==v])
    return result


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('run','seedfile','html','response'):cli.add_argument(arg,type=Path)
    cli.add_argument('--replicate',action='store_true')
    print(json.dumps(score(**vars(cli.parse_args())),indent=2))
