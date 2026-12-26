"""Create complementary masked reader packets. This module never loads the key."""
import argparse
import base64
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from lock import verify

def digest(s):
    return sha256(s.encode()).hexdigest()

def assignment(block,reader):
    if block not in range(1,6) or reader not in (1,2):
        raise ValueError('expected block 1–5 and reader 1 or 2')
    keys=sorted((f'{n:03d}' for n in range(1,101)),key=lambda k:digest('branch-study-v1/'+k))
    tag=f'PR139-B{block}R{reader}-v1'
    tasks=[]
    for i,k in enumerate(keys[20*(block-1):20*block]):
        parity=int(digest(f'arm/{block}/{i//2}')[:8],16)%2
        cue=bool((parity+i+reader)%2)
        # Same image, orientation and A/B labels for the two readers at a site.
        flags=int(digest('orientation/'+k)[:8],16)
        tasks.append(dict(id=digest(tag+'/'+k)[:14],key=k,arm='cue' if cue else 'plain',
                          flip=bool(flags&1),swap=bool(flags&2)))
    return tag,tasks

def encode(img):
    buf=BytesIO()
    Image.fromarray(img).save(buf,format='JPEG',quality=92,optimize=True)
    return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()

def display(ct,flip):
    # Common window across neighbouring sections. Pixels stored as x,y in the CT stack.
    stack=gaussian_filter(ct,(.85,.40,.40))[[4,8,12,16,20]].transpose(0,2,1)
    lo,hi=np.percentile(stack,[.6,99.6])
    if hi-lo<1:
        raise ValueError('no usable contrast')
    arr=np.clip((stack-lo)*255/(hi-lo),0,255).astype('u1')
    return arr[:,::-1] if flip else arr

def project(xy,flip):
    return [[round(float(x),4),round(float(160-y if flip else y),4)] for x,y in xy]

def item(folder,ct_fit,task):
    with np.load(folder/(task['key']+'.npz'),allow_pickle=False) as data:
        ct=data['ct']
        if sha256(ct.astype('<f4').tobytes()).hexdigest()!=ct_fit['section_sha256']:
            raise ValueError('different CT')
        points=data['points'][[0,2,1] if task['swap'] else [0,1,2]]
        ims=[encode(img) for img in display(ct,task['flip'])]
    path=ct_fit['trace'] if task['arm']=='cue' else []
    return dict(id=task['id'],arm=task['arm'],images=ims,w=301,h=161,
                points=project(points,task['flip']),trace=project(path,task['flip']))

def build(folder,out):
    verify(folder)
    fits=json.loads((folder/'ct.json').read_text())
    view=Path(__file__).with_name('view.html').read_text()
    if view.count('__PACK__')!=1:
        raise ValueError('invalid viewer')
    out.mkdir(exist_ok=False)
    for block in range(1,6):
        for reader in (1,2):
            tag,tasks=assignment(block,reader)
            cases=[item(folder,fits[t['key']],t) for t in tasks]
            payload=json.dumps(dict(id=tag,version=1,cases=cases),separators=(',',':'))
            (out/(tag+'.html')).write_text(view.replace('__PACK__',payload))
            print(tag,len(cases))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    build(**vars(p.parse_args()))
