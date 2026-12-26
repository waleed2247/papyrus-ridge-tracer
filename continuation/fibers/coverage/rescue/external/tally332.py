"""Offline audit of the released PHerc. 332 decisions and outcome tables. Standard library only."""
import csv
import sys
from pathlib import Path
from frozen import Evidence

HERE = Path(__file__).resolve().parent
CHECKS = ['original','review','low','few','split','changed','extended']


def read(name):
    with (HERE/(name+'.csv')).open() as f:
        rows = list(csv.DictReader(f))
    data = {r['patch']:r for r in rows}
    if not rows or len(data)!=len(rows):
        raise ValueError('Invalid inventory '+name)
    return data


def cases(prefix,suffix):
    rows = read(prefix+suffix)
    scores = read('scores'+suffix)
    if rows.keys()!=scores.keys():
        raise ValueError('Patch IDs differ')
    for key,r in rows.items():
        s = scores[key]
        if (int(s['cells'])!=1600 or int(s['wrong'])!=int(s['uncovered'])+int(s['distant'])
                or float(s['wrong_pct'])!=int(s['wrong'])/16
                or int(s['failed'])!=(int(s['wrong'])>160)):
            raise ValueError('Bad score '+key)
        states = r['states']
        if (len(states)!=200 or int(r['vertices'])!=200 or set(states)-set('AD.X')
                or states.count('A')!=int(r['top'])
                or states.count('A')+states.count('D')!=int(r['seen'])):
            raise ValueError('Invalid support array '+key)
        strong = []
        for tag,start in [('start',0),('growth',10)]:
            half = ''.join(states[j:j+10] for j in range(start,200,20))
            seen = int(r[tag+'_seen'])
            top = int(r[tag+'_top'])
            if (seen!=half.count('A')+half.count('D') or not half.count('A')<=top<=seen
                    or (r[tag+'_lead']==r['leader'] and half.count('A')!=top)):
                raise ValueError('Invalid regional votes '+key)
            strong.append(seen>=30 and 20*top>=19*seen)
        def count(k):
            return (int(r[k+'_kept']),int(r[k+'_quads'])) if r[k+'_kept'] else None
        refused = int(r['trusted'])*2<200 or int(r['full_quads'])==0
        if refused!=int(r['refused']):
            raise ValueError('Invalid refusal '+key)
        flags = Evidence(200,count('full'),count('growth'),(int(r['top']),int(r['seen'])),refused).evaluate()
        for k,v in flags.items():
            val = '' if v is None else str(int(v))
            if r[k]!=val or (prefix=='screen' and val!=s[k]):
                raise ValueError('Decision mismatch '+key+' '+k)
        flags.update(low=seen<50,few=seen<30,split=20*top<19*seen,
                     changed=all(strong) and r['start_lead']!=r['growth_lead'])
        flags['extended'] = any(flags[k] for k in ('review','low','few','split','changed'))
        if suffix in ('_next','_lower'):
            f = read('flags'+suffix)[key]
            if (int(f['voted'])!=seen or int(f['agree'])!=top or int(f['base'])!=flags['review']
                    or any(int(f[k])!=flags[k] for k in CHECKS[2:])):
                raise ValueError('New decision changed '+key)
        if suffix=='_lower':
            x = read('stable_lower')[key]
            with (HERE/'phases_lower.csv').open() as f:
                rows = [q for q in csv.DictReader(f) if q['patch']==key]
            if [q['offset'] for q in rows]!=['0','1','2','all'] or rows[0]['growth_seen']!=r['growth_seen']:
                raise ValueError('Missing or changed offset '+key)
            counts = [int(q['growth_seen']) for q in rows]
            if counts!=[int(x[c]) for c in ('n0','n1','n2','dense')] or x['base']!=r['review']:
                raise ValueError('Phase count mismatch '+key)
            flags['low_all_three'] = max(counts[:3])<50
            flags['unstable'] = min(counts[:3])<50<=max(counts[:3])
            flags['stable'] = flags['review'] or flags['low_all_three']
            if any(int(x[k])!=flags[k] for k in ('low_all_three','unstable')) or int(x['review'])!=flags['stable']:
                raise ValueError('Stability check changed '+key)
        yield key,0 if prefix=='reference' else int(s['failed']),flags


def tables():
    for label,kind,groups,expected in [
        ('ATLAS','screen',['45','55'],10),('ATLAS45','screen',['45'],5),
        ('ATLAS55','screen',['55'],5),('shifted','moved',['45','55'],10),
        ('unchanged','reference',['45','55'],10),('graph','screen',['_graph'],24),
        ('next','screen',['_next'],32),('lower','screen',['_lower'],32)]:
        items = [item for group in groups for item in cases(kind,group)]
        if len({k for k,_,_ in items})!=expected:
            raise ValueError('Unexpected sample count')
        for subset in ('all','complete','partial'):
            pairs = [(fail,r) for _,fail,r in items if subset=='all' or r['complete']==(subset=='complete')]
            if subset!='all' and len(pairs) in (0,len(items)):
                continue
            for k in CHECKS+(['low_all_three','unstable','stable'] if label=='lower' else []):
                fail = sum(y for y,r in pairs)
                hit = sum(y and r[k] for y,r in pairs)
                false = sum((1-y) and r[k] for y,r in pairs)
                yield dict(sample=label,subset=subset,check=k,failures=fail,flagged_failures=hit,
                           misses=fail-hit,successes=len(pairs)-fail,flagged_successes=false,
                           reviews=hit+false,unresolved=sum(r[k] is None for y,r in pairs))


if __name__=='__main__':
    data=list(tables())
    writer=csv.DictWriter(sys.stdout,fieldnames=list(data[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
