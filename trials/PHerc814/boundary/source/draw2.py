"""A distinct holdout after the first locked validation. Reuse original geometry filters."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.spatial.distance import cdist
import draw
from exposure.audit import check
from reg814.transform import coarse_to_mid
from boundary import RIM
D=Path(__file__).resolve().parent
OUT=D/'followup'
# The full previous acquisition in source and comparison frames is now off limits.
blocks=[]
for name in ('native','second'):
    keys=sorted(set().union(*(json.loads(p.read_text()).keys() for p in (D/name).glob('*.json'))))
    blocks.append(np.array([list(map(int,k.split('/')))[::-1] for k in keys])*128+63.5)
prior=np.concatenate([np.load(t)[RIM] for t in (D/'draw').glob('*.npy')])
def more(n,q,pad):
    ans=check(n,q,pad)
    if not ans['ok']:return ans
    if n==0 and np.min(cdist(q,prior))*.009362<1.5:
        return dict(ok=False)
    pitch=[9.362,2.399][n]
    lo=np.floor(q.min(0)-pad/pitch)
    hi=np.floor(q.max(0)+pad/pitch)+1
    dist=np.linalg.norm(np.maximum(abs(blocks[n]-(hi+lo)/2)-(hi-lo+1)/2-64,0),axis=-1)
    mm=float(np.min(dist))*pitch/1000
    return dict(ok=mm>0,mm=min(mm,ans['mm']))

def main(folder):
    import tempfile,shutil
    with tempfile.TemporaryDirectory() as temp:
        draw.BASE=Path(temp)
        (draw.BASE/'exposure').mkdir()
        for f in ['mesh-hashes.json','exposure/previous.csv']:shutil.copyfile(D/f,draw.BASE/f)
        draw.check=more
        draw.h=lambda b:hashlib.sha256(b.replace(b'RIM814.v1|',b'RIM814.v2|') if b.startswith(b'RIM814.v1|') else b).hexdigest()
        draw.draw(folder)
        items=json.loads((draw.BASE/'draw/sites.json').read_text())
        dst=OUT/'draw';dst.mkdir(parents=True)
        for s in items:
            old=s['id'];s['id']='U'+old[1:]
            shutil.copyfile(draw.BASE/'draw'/(old+'.npy'),dst/(s['id']+'.npy'))
        shutil.copyfile(draw.BASE/'draw/tally.json',dst/'tally.json')
        (dst/'sites.json').write_text(json.dumps(items,indent=2)+'\n')
if __name__=='__main__':
    import sys
    main(Path(sys.argv[1]))
