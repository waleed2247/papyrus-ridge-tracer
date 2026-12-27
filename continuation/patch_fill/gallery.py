"""Make the offline CT review sheet from the six prespecified examples."""
import base64
import io
import json
from pathlib import Path
import sys
from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent

def png(a,window):
    lo,hi=window
    if not hi>lo:
        raise ValueError("empty CT window")
    shown=np.clip((a-lo)*255/(hi-lo),0,255)
    buf=io.BytesIO()
    Image.fromarray(np.nan_to_num(shown).astype('u1')).save(buf,format='PNG')
    return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()

def pack(path,site,scroll,role):
    with np.load(path,allow_pickle=False) as q:
        window=np.nanpercentile(q['surf0'],[1,99.5])
        xy=np.nanpercentile(q['xy'],[.5,99.8])
        return dict(scroll=scroll,site=site,role=role,
                    z=q['zs'].astype(int).tolist(),xyz=q['point'].round(2).tolist(),
                    error=q['errors'].round(1).tolist(),
                    surf=[png(q['surf'+str(i)],window) for i in range(3)],
                    xy=[png(t,xy) for t in q['xy']],
                    lines=[[q[f'l{i}_{j}'].round(3).tolist() for j in range(3)] for i in range(3)])

def make(source,output):
    results=json.loads((HERE/'results.json').read_text())
    cases=[]
    for role in ('typical','loss','gain'):
        for scroll,key in [('paris','paris'),('1667','interior')]:
            record=results[key]['0']['examples'][role]
            cases.append(pack(source/f'{scroll}-{role}.npz',record,scroll,role))
    template=(HERE/'viewer.template.html').read_text()
    output.write_text(template.replace('/*RECORDS*/[]',json.dumps(cases,allow_nan=False,separators=(',',':'))),encoding='utf-8')

if __name__=='__main__':
    make(*map(Path,sys.argv[1:]))
