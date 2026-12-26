"""New-growth checks specified in TRACKS.md. Evaluate independently and with the existing alerts."""
from argparse import ArgumentParser
from pathlib import Path
from screen332 import index
from predict332 import save


def check(row):
    states = row['states']
    if (row['review'] not in ('0','1') or len(states)!=200 or set(states)-set('AD.X')
            or int(row['vertices'])!=200):
        raise ValueError('Need a complete 10 by 20 grid and a known original decision')
    strong = []
    for begin,tag in ((0,'start'),(10,'growth')):
        region = ''.join(states[i:i+10] for i in range(begin,200,20))
        seen = region.count('A')+region.count('D')
        top = int(row[tag+'_top'])
        if seen!=int(row[tag+'_seen']) or not region.count('A')<=top<=seen:
            raise ValueError('Invalid regional counts')
        strong.append(seen>=30 and 20*top>=19*seen)
    low = 2*seen < len(region)
    few = seen<30
    split = 20*top < 19*seen
    changed = all(strong) and row['start_lead']!=row['growth_lead']
    return dict(patch=row['patch'],base=int(row['review']),voted=seen,agree=top,
                low=int(low),few=int(few),split=int(split),changed=int(changed),
                extended=int(row['review']=='1' or low or few or split or changed))


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('screen',type=Path)
    cli.add_argument('out',type=Path)
    a = cli.parse_args()
    save(a.out,[check(r) for r in index(a.screen).values()])
