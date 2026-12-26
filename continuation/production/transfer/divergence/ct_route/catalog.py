"""Read the two public places CSVs. Emit P and coarse growth direction only."""
import csv
import io
from hashlib import sha256
from pathlib import Path
import numpy as np

PINS={'1451':'5774842b4e4c0e667a0662e04873c17b283f7c92c400bad4bcc63ab96865ec98',
      '0139':'ea645cfb5ab48e5ec96ca16c2fa416fa3e056515dc9c3087d2a39e386bca5636'}
PITCH={'1451':2.399,'0139':9.362}
SCALE={'1451':4,'0139':1}
VOLUME={'1451':'20260319101107','0139':'20250728140407'}


def catalog(file,scroll):
    buf=Path(file).read_bytes()
    if sha256(buf).hexdigest()!=PINS[scroll]:
        raise ValueError('different places file')
    suffix='_9um' if scroll=='0139' else ''
    groups={}
    for r in csv.DictReader(io.StringIO(buf.decode('utf-8-sig'))):
        e=groups.setdefault(int(r['place']),{})
        name=r['mark'].strip()
        if name in e:
            raise ValueError('duplicate')
        e[name]=np.array([float(r[a+suffix]) for a in 'xyz'])
    if len(groups)!=({'1451':1195,'0139':9811}[scroll]):
        raise ValueError('incomplete')
    return {i:np.stack([e[k] for k in ('P','Abd Elilah','AndreasHad04')]) for i,e in groups.items()}


def choose(groups,scroll):
    original=list(range(1,21)) if scroll=='1451' else []
    seen=[groups[i][0] for i in original]
    picked=[]
    # Roll-specific hash draws. Condition only on separation of common starts.
    for i in sorted(set(groups)-set(original),
                    key=lambda i:sha256(f'route-v1/{scroll}/{i}'.encode()).digest()):
        p=groups[i][0]
        if any(np.linalg.norm(p-q)*PITCH[scroll]<5000 for q in seen):
            continue
        picked.append(i)
        seen.append(p)
        if len(picked)==12:
            break
    if len(picked)!=12:
        raise ValueError('incomplete draw')
    return original+picked


def start(row):
    p,source=row[:2]
    x,y=source[:2]-p[:2]
    if not np.isfinite([x,y,*p]).all() or np.hypot(x,y)<1:
        raise ValueError('invalid bearing')
    bearing=round(np.arctan2(y,x)*12/np.pi)%24
    return p,int(bearing)


def fixtures(base):
    for s in ('1451','0139'):
        g=catalog(Path(base)/(s+'.csv'),s)
        for i in choose(g,s):
            yield s,i,*start(g[i])
