"""Census of existing missing components. Never masks a valid vertex or accepts a repair."""
from pathlib import Path
from collections import Counter
import sys, json, csv
from hashlib import sha256
import numpy as np
from accept import plain
from propose import candidate
from gaps import inventory, known_edges
from read_gp import SITES
from read1667 import DIGESTS
from ct_sample import PITCH_UM,SCAN
HERE=Path(__file__).resolve().parent

def run(root,out):
    out.mkdir(exist_ok=False)
    hashes={k:h for h,k in (s.split() for s in (HERE/'SHA256SUMS').read_text().splitlines())}
    inputs=[('paris',s,root/'meshgp'/s) for s in SITES]+[('1667','20260612121456',root/'mesh1667')]
    rows=[]
    for sc,sid,path in inputs:
        pitch=PITCH_UM[sc]
        src=plain(path,SCAN[sc],0,pitch)
        for f,h in src.files.items():
            if h!=(hashes[sid+'/'+f] if sc=='paris' else DIGESTS[f]):
                raise ValueError('Source digest mismatch')
        for item in inventory(src.valid):
            r,c=item['row'],item['col']
            row=dict(scroll=sc,segment=sid,**item,reason='',proposal_sha256='',max_step_um='',known_min_um='',known_max_um='')
            if item['status']=='candidate':
                tile=src.xyz[r-5:r+6,c-5:c+6]
                if sc=='paris' and sid=='20231022170901' and (r,c)==(206,1196):
                    (out/'paris-window.json').write_text(json.dumps(tile.tolist())+'\n')
                lo,hi=known_edges(tile,pitch)
                row.update(known_min_um=round(lo,4),known_max_um=round(hi,4))
                try:
                    patch,steps=candidate(tile,pitch,gaps_only=True)
                except ValueError as e:
                    row.update(status='refused',reason=str(e))
                else:
                    changed=(tile!=patch).any(-1)
                    if not np.array_equal(changed,(tile==-1).all(-1)) or changed.sum()!=item['missing']:
                        raise RuntimeError('Unexpected change')
                    row.update(status='proposed',proposal_sha256=sha256(patch.astype('<f4').tobytes()).hexdigest(),max_step_um=round(steps[-1],4))
                print(row,flush=True)
            rows.append(row)
        del src
    with (out/'components.csv').open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    print(Counter(r['status'] for r in rows))

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
