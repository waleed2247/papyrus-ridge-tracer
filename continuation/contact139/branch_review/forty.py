"""Recount rounded public OneSheet rows. No path reconstruction or new predictions."""
import json
from pathlib import Path
import sys
from hashlib import sha256

def count(path):
    if sha256(path.read_bytes()).hexdigest()!='df55878bfb0dd25d299050e07d39898d7b12be67ff71e445a8d02a4d13defd8e':
        raise ValueError('different follow-forty.json')
    rows=json.loads(path.read_text())['walks']
    if {(r['set'],r['walk']) for r in rows}!={(s,i) for s in [1,2] for i in range(1,21)} or len(rows)!=40:
        raise ValueError('incomplete walks')
    totals=[0]*4
    pairs=[0]*4
    for r in rows:
        pairs[2*int(r['follow_sheet.py mm']>=2)+int(r['his mm']>=2)]+=1
        raw=r['places beyond 0.5 mm where both agree, ours right, others, ours right']
        totals=[x+y for x,y in zip(totals,raw)]
    a,ar,b,br=totals
    return dict(neither=pairs[0],ridge_only=pairs[1],one_only=pairs[2],both=pairs[3],
                agreeing=a,agreeing_within=ar,other=b,other_within=br,
                flagged_share=b/(a+b),captured_share=(b-br)/(a-ar+b-br),
                identical_grids=sum(r['rebuilt bit for bit'] for r in rows))

if __name__=='__main__':
    print(json.dumps(count(Path(sys.argv[1])),indent=2))
