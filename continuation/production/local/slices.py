"""Visualize 3 nearby native planes per split. Original meshes, original card order."""
from pathlib import Path
import argparse,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import split_view as v
from review_card import ORDER

ORANGE='#ffac48'
BLUE='#4bdfff'
INK='#113042'


def render(work,pred,cache,out):
    pins=json.loads((v.HERE/'split-ct.json').read_text())
    v.stage(cache,pins['ct'],True)
    result=Image.new('RGB',(2080,1925),'white')
    pen=ImageDraw.Draw(result)
    def text(x,y,s,pt=26,bold=False,tint=INK):
        font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',pt)
        if pen.textbbox((x,y),s,font=font,anchor='lt')[2]>2060:
            raise ValueError(s)
        pen.text((x,y),s,font=font,fill=tint,anchor='lt')
    text(28,26,'PHerc. 139    /    Following the same two cuts through depth',47,True)
    text(30,95,'Native XY   ·   9.362 µm voxels   ·   56.2 µm between rows   ·   Each pair shows identical CT with and without contours',29)
    for i,case in enumerate(v.CASES):
        center,grids=v.grids(work,pred,case,pins['xyz'])
        x=28+i*1022
        grid=grids[0]
        if not all(np.array_equal(g[:,:40],grid[:,:40]) for g in grids):
            raise ValueError('inconsistent start')
        text(x,165,f'Card row {i+1}    /    w{case[1]:03d} L{case[2]}',34,True)
        pen.rounded_rectangle([x,221,x+998,283],radius=6,fill=INK)
        for t,method in enumerate(ORDER[i]):
            word='GrowPatch + smooth' if method==2 else 'Local CT repair'
            text(x+20+490*t,239,('A   ' if t==0 else 'B   ')+word,28,True,[ORANGE,BLUE][t])
        for j,delta in enumerate((-6,0,6)):
            y=300+j*500
            org=center+[0,0,delta]
            img=v.crop(cache,org,pins['ct'])
            size=485
            fields=img.convert('RGB').resize((size,size),Image.Resampling.NEAREST)
            result.paste(fields,(x,y))
            pen.rectangle([x,y,x+152,y+39],fill=INK)
            text(x+10,y+7,f'z = {org[2]}',24,True,'white')
            scale=6
            surf=img.convert('RGB').resize((v.W*scale,v.W*scale),Image.Resampling.NEAREST)
            d=ImageDraw.Draw(surf)
            def xy(t):
                return (t-org[:2]+v.R+.5)*scale-.5
            def line(q,col,thick,period=None):
                pieces=xy(v.segments(q,org[2]))
                for a,b in pieces:
                    if np.any(np.minimum(a,b)>v.W*scale+15) or np.any(np.maximum(a,b)<-15):
                        continue
                    length=np.linalg.norm(b-a)
                    if period is None:
                        d.line(tuple([*a,*b]),fill=col,width=thick)
                    else:
                        # Dot positions use only the actual intersection segment.
                        for p in np.linspace(a,b,max(1,int(np.ceil(length/period))),endpoint=False):
                            u,w=p
                            d.ellipse((u-thick,w-thick,u+thick,w+thick),fill=col)
            line(grid[:,:40],'#182737',11)
            line(grid[:,:40],'white',6)
            a,b=[grids[k][:,39:] for k in ORDER[i]]
            line(a,INK,11)
            line(a,ORANGE,7)
            line(b,INK,6,16)
            line(b,BLUE,4,16)
            edge=grid[:,39]
            idx,=np.flatnonzero((edge[1:,2]>org[2])!=(edge[:-1,2]>org[2]))
            start,end=edge[idx],edge[idx+1]
            u,w=xy((start+(end-start)*(org[2]-start[2])/(end[2]-start[2]))[:2])
            d.ellipse((u-13,w-13,u+13,w+13),fill=INK,outline='white',width=5)
            result.paste(surf.resize((size,size),Image.Resampling.LANCZOS),(x+500,y))
    span=round(500/v.PITCH*485/v.W)
    pen.line((30,1823,30+span-1,1823),fill=INK,width=7)
    text(214,1809,'0.5 mm      White = checked strip      Orange solid = A      Blue dots = B      Methods switch sides between the two cases.',25,True)
    text(30,1865,'Scan 20250728140407   ·   G. Angelotti et al.   ·   Vesuvius Challenge / ESRF   ·   scrollprize.org/data   ·   CC BY-NC 4.0   ·   CT crops with mesh overlays',24)
    with out.open('xb') as f:
        result.save(f,format='PNG')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('work','pred','cache','out'):
        p.add_argument(key,type=Path)
    render(**vars(p.parse_args()))
