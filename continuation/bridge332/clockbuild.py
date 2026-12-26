"""Make two complementary offline line-edit packets. Keep the coordinator keys local."""
import argparse
import base64
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d

from acquire import sources
from bench import arc,at
from guides import geometry
from confirm import hybrid
import volume

PROTOCOL='ridge-clock-1'
HERE=Path(__file__).parent

def order():
    return sorted([f'L{j:02}' for j in range(1,52)],key=lambda s:sha256((PROTOCOL+'/'+s).encode()).hexdigest())

def schedule(variant):
    names=order()
    schedule=[(names[0],0,0),(names[1],1,1)]
    for block in (0,1):
        for j,k in enumerate(names[2:14]):
            schedule.append((k,(j%2)^block,([0,1,1,0][j%4])^block))
    for i,(line,side,m) in enumerate(schedule):
        yield dict(id=f'{i+1:02}',practice=i<2,method=('straight','guided')[m^(variant-1)],line=line,side='HI'[side])

def examples(folder):
    required={(r['line'],r['side']) for r in schedule(1)}
    for j,(path,digest) in enumerate(sources(folder),1):
        line=f'L{j:02}'
        if line not in order()[:14]:
            continue
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError('changed input')
        p=np.array([v['position'] if isinstance(v,dict) else v for v in json.loads(raw)['line_points']],float)
        d=arc(p)
        for sign,side in [(-1,'H'),(1,'I')]:
            if (line,side) not in required:
                continue
            s=d[-1]/2+sign*6672+np.linspace(-500,500,5)
            if s[0]<0 or s[-1]>d[-1]:
                raise ValueError('short reference')
            pts=at(p,d,s)
            pieces=[pts[:1]]
            for i in range(4):
                pieces.extend((p[(d>s[i])&(d<s[i+1])],pts[i+1:i+2]))
            yield (line,side),pts,np.vstack(pieces)

def pixel_data(view):
    lo,hi=np.percentile(view,[1,99])
    image=Image.fromarray(np.clip((view.T-lo)*249/max(hi-lo,1)+3,0,255).astype('u1'))
    b=BytesIO()
    image.save(b,format='PNG')
    return base64.b64encode(b.getvalue()).decode()

def make_item(pair,cache,pins):
    _,v,grid=geometry(pair)
    view=gaussian_filter1d(volume.sample(cache,grid,pins),1.25,axis=0)[4]
    if not np.isfinite(view).all():
        raise ValueError('CT sampling error')
    image=pixel_data(view)
    fallback=False
    try:
        curve=hybrid(pair,cache)
    except ValueError as e:
        if str(e)!='insufficient CT support':
            raise
        fallback=True
        curve=pair
    result={}
    for method,path in [('straight',pair),('guided',curve)]:
        t=np.linspace(0,1,len(path))
        y=(path-pair[0])@v/4
        if not np.allclose(path,pair[0]+t[:,None]*(pair[1]-pair[0])+4*y[:,None]*v,atol=1e-6,rtol=0):
            raise ValueError('display geometry does not match export')
        result[method]=(dict(image=image,points=np.stack([t,y],1).round(10).tolist(),
                             width=len(view),scale=round(float(np.linalg.norm(pair[1]-pair[0]))*2.399,2)),
                        dict(pair=pair.tolist(),initial=path.tolist(),fallback=bool(method=='guided' and fallback)))
    return result

def main(folder,cache,out):
    tasks=list(examples(folder))
    assert len(tasks)==26
    need=set()
    for k,a,_ in tasks:
        for p in zip(a,a[1:]):
            need.update(volume.keys(geometry(p)[2]))
    print(len(need),'scan chunks',flush=True)
    pins=volume.preload(cache,need,10)
    items={}
    for k,a,ref in tasks:
        items[k]=(ref,[make_item(a[i:i+2],cache,pins) for i in range(4)])
    template=(HERE/'clock.html').read_text()
    if template.count('/*PACKET*/null')!=1:
        raise ValueError('malformed interface')
    out.mkdir(parents=True)
    (out/'scan-pins.json').write_text(json.dumps(pins,sort_keys=True))
    for v in [1,2]:
        data=[]
        keys=[]
        for row in schedule(v):
            ref,parts=items[row['line'],row['side']]
            display,hidden=zip(*(part[row['method']] for part in parts))
            data.append(dict(id=row['id'],practice=row['practice'],spans=display))
            keys.append(dict(row,ref=ref.tolist(),spans=hidden))
        payload=dict(protocol=PROTOCOL,cases=data)
        tag=sha256((template+json.dumps(payload,sort_keys=True)).encode()).hexdigest()
        payload['packet']=tag
        code=template.replace('/*PACKET*/null',json.dumps(payload,separators=(',',':')))
        (out/f'PHerc332-Trace-{v}.html').write_text(code)
        (out/f'key-{v}.json').write_text(json.dumps(dict(protocol=PROTOCOL,packet=tag,cases=keys),separators=(',',':')))
        print(v,tag,sum(s['fallback'] for k in keys for s in k['spans']),'fallbacks')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ('folder','cache','out'):
        cli.add_argument(k,type=Path)
    main(**vars(cli.parse_args()))
