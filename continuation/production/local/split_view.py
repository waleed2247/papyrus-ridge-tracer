"""Matched native PHerc. 139 XY sections through the two edited split centers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
BASE=('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
      'PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/')
CASES=[('A',56,0,160,'gp1','smooth'),('E',58,1,192,'gpE','E-smooth-fit')]
PITCH=9.362
R=82
W=2*R+1
ZOOM=3
SIZE=W*ZOOM
TEAL='#006e63'
INK='#0d313d'
GRAY='#45606b'
REF='#ffbd54'
EDIT='#35efed'
SEED='#ffffff'


def stage(cache, pins, offline):
    cache.mkdir(exist_ok=True,parents=True)
    def read(key):
        dest=cache/key
        if offline or dest.is_file():
            data=dest.read_bytes()
        else:
            with urlopen(BASE+key.replace('_','/'),timeout=60) as response:
                data=response.read(128**3+1)
        if sha256(data).hexdigest()!=pins[key]:
            raise ValueError('altered CT input '+key)
        if not dest.exists():
            with dest.open('xb') as f:
                f.write(data)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(read,pins))
    header=json.loads((cache/'0_.zarray').read_text())
    if (header['chunks']!=[128]*3 or header['dtype']!='|u1' or header['order']!='C'
            or header['compressor'] is not None):
        raise ValueError('invalid CT format')


def crop(cache,center,pins):
    x,y,z=center
    a,b=x-R,y-R
    ct=np.empty((W,W),dtype=np.uint8)
    for j in range(b//128,(b+W-1)//128+1):
        for i in range(a//128,(a+W-1)//128+1):
            key=f'0_{z//128}_{j}_{i}'
            raw=(cache/key).read_bytes()
            if sha256(raw).hexdigest()!=pins[key]:
                raise ValueError(key)
            patch=np.frombuffer(raw,dtype=np.uint8).reshape(128,128,128)[z%128]
            u,v=max(i*128,a),max(j*128,b)
            h,k=min(i*128+128,a+W),min(j*128+128,b+W)
            ct[v-b:k-b,u-a:h-a]=patch[v-j*128:k-j*128,u-i*128:h-i*128]
    return Image.fromarray(np.clip((ct.astype(float)-30)*240/130+15,15,255).astype('u1'))


def grids(work,pred,case,pins):
    letter,w,num,row,g,s=case
    name=f'0139_w{w:03d}__07_extend_side_k40_s320__L{num}'
    paths=[work/'cases'/name/'arrays.npz',work/g/(name+'.npz'),
           work/s/(name+'.npz'),pred/(name+'.npz')]
    grids=[]
    for i,path in enumerate(paths):
        with np.load(path,allow_pickle=False) as src:
            q=src['Q' if i else 'P'][52:372,12:372]
            if q.dtype!=np.dtype('<f4') or sha256(q.tobytes()).hexdigest()!=pins[letter][i]:
                raise ValueError('unexpected geometry '+str(path))
            grids.append(q.astype(float))
    return np.rint(grids[0][row,45]).astype(int),grids


def segments(q,z):
    """Intersect a-c triangulated quads with z. No extrapolation or gap joins."""
    a,b,c,d=q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]
    triplets=np.stack((a,b,c,a,c,d),axis=2).reshape(-1,3,3)
    high=triplets[:,:,2]>z
    keep=high.any(1)&~high.all(1)
    p=triplets[keep]
    count=np.zeros(len(p),dtype=int)
    out=np.empty((len(p),2,2),dtype=float)
    for i,j in ((0,1),(1,2),(2,0)):
        k=(p[:,i,2]>z)!=(p[:,j,2]>z)
        x,y=p[k,i],p[k,j]
        ratio=(z-x[:,2])/(y[:,2]-x[:,2])
        out[k,count[k]]=x[:,:2]+(y-x)[:,:2]*ratio[:,None]
        count[k]+=1
    if not (count==2).all():
        raise ValueError('invalid section')
    return out


def panel(base,center,ref,q):
    scale=ZOOM*2
    im=base.resize((W*scale,W*scale),Image.Resampling.NEAREST).convert('RGB')
    if q is None:
        return im.resize((SIZE,SIZE),Image.Resampling.LANCZOS)
    x,y,z=center
    d=ImageDraw.Draw(im)
    def xy(a):
        return (a-[x-R,y-R]+.5)*scale-.5
    def stroke(mesh,color,width):
        lines=xy(segments(mesh,z))
        for tint,lw in [('#142932',width+3),(color,width)]:
            for line in lines:
                d.line(tuple(line.ravel()),fill=tint,width=lw)
                for u,v in line:
                    rad=lw/2-.5
                    d.ellipse((u-rad,v-rad,u+rad,v+rad),fill=tint)
    stroke(ref[:,:40],SEED,6)
    stroke(ref[:,39:],REF,14)
    stroke(q[:,39:],EDIT,7)
    side=ref[:,39]
    j=np.flatnonzero((side[1:,2]>z)!=(side[:-1,2]>z))
    if len(j)!=1:
        raise ValueError('ambiguous seam')
    a,b=side[j[0]],side[j[0]+1]
    u,v=xy((a+(b-a)*(z-a[2])/(b[2]-a[2]))[:2])
    d.ellipse((u-13,v-13,u+13,v+13),fill='#142932',outline='white',width=5)
    return im.resize((SIZE,SIZE),Image.Resampling.LANCZOS)


def render(a):
    pins=json.loads((HERE/'split-ct.json').read_text())
    stage(a.cache,pins['ct'],a.offline)
    im=Image.new('RGB',(2130,1604),'white')
    d=ImageDraw.Draw(im)
    @lru_cache(None)
    def font(size,bold):
        fname='DejaVuSans'+('-Bold' if bold else '')+'.ttf'
        return ImageFont.truetype(str(a.font_dir/fname) if a.font_dir else fname,size)
    def text(x,y,s,size,b=False,tint=INK):
        d.text((x,y),s,font=font(size,b),fill=tint,anchor='lt')
    text(44,28,'PHerc. 139    /    Local repairs at two tracer splits',46,True)
    text(45,99,'Native XY sections   •   Scan 20250728140407   •   9.362 µm voxels   •   Identical CT window in every column',27,False,GRAY)
    for i,title in enumerate(('CT alone','VC3D GrowPatch','GrowPatch + smooth','Local repair')):
        text(44+516*i,153,title,30,True,TEAL if i==3 else INK)
    for j,case in enumerate(CASES):
        letter,w,num,row,g,s=case
        center,surfs=grids(a.work,a.pred,case,pins['xyz'])
        base=crop(a.cache,center,pins['ct'])
        with np.load(a.masks,allow_pickle=False) as scored:
            errors=scored[letter][:3,row-5:row+6,:11]
        if errors.shape!=(3,11,11) or errors.dtype!=bool:
            raise ValueError('expected three 11 by 11 3D error masks')
        counts=errors.sum(axis=(1,2)).tolist()
        if counts!=[[121,121,90],[45,52,0]][j]:
            raise ValueError('different scoring result')
        top=208+j*596
        print(letter,'center XYZ',center,'3D errors',counts)
        for i,q in enumerate([None]+surfs[1:]):
            x=44+516*i
            tile=panel(base,center,surfs[0],q)
            im.paste(tile,(x,top))
            if i==0:
                label=f'{letter}   w{w:03d} L{num}    •    z = {center[2]}'
                text(x,top+515,label,26,True)
            else:
                text(x,top+515,f'{counts[i-1]} / 121 errors in 3D',26,True,TEAL if i==3 else INK)
    d.line((44,1372,2087,1372),fill='#bfd1ce',width=3)
    d.rounded_rectangle((44,1394,104,1432),radius=3,fill='#263f48')
    d.line((51,1413,97,1413),fill='white',width=4)
    d.ellipse((82,1405,98,1421),fill='#263f48',outline='white',width=3)
    text(120,1400,'Checked strip and last known column',25)
    for x,tint,word in [(640,REF,'Reference mesh'),(993,EDIT,'Tested mesh')]:
        d.rounded_rectangle((x,1394,x+64,1432),radius=3,fill='#263f48')
        d.line((x+8,1413,x+56,1413),fill=tint,width=5)
        text(x+80,1400,word,25)
    span=round(.5*1000/PITCH*ZOOM)
    d.line((1550,1413,1550+span-1,1413),fill=INK,width=7)
    text(1732,1400,'0.5 mm at this scale',25)
    text(44,1462,'Counts use the full 11 × 11 reference neighborhood around each split. The XY contours show triangle intersections on one slice.',25)
    text(44,1508,'The CT crop is centered on the rounded reference vertex. A zero count indicates local reference agreement. Sheet identity remains unverified.',24,False,GRAY)
    text(44,1553,'G. Angelotti et al.  •  Vesuvius Challenge / ESRF  •  scrollprize.org/data  •  CC BY-NC 4.0  •  Cropped CT with mesh overlays',23,False,GRAY)
    with a.out.open('xb') as f:
        im.save(f,format='PNG')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('work','pred','masks','cache','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--font-dir',type=Path)
    p.add_argument('--offline',action='store_true')
    render(p.parse_args())
