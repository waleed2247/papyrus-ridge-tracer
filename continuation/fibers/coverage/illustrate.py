"""Illustrate the review selection on the original short w059 case."""
import argparse
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont
import numpy as np
from cards import load,category,PALETTE
from review_tiles import experiment,counts

NAME='0139_w059__04_extend_side_k40_s40__L0'
INK='#18313f'
MUTED='#435d6b'
BG='#ffffff'
FIRE=(202,69,32)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('maps','labels','out'):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    v,raw,l,s,_,_=load(a.maps/(NAME+'.npz'))
    bad=np.load(a.labels/(NAME+'.npy'),allow_pickle=False)
    if not v.all() or v.shape!=(40,40):
        raise ValueError('unexpected w059 layout')
    local=l<=36
    stat=experiment(v,l,raw,bad)
    if stat['local_tie_bands'] or stat['review_cells']!=320:
        raise ValueError('unexpected review bands')
    chosen=counts(local).argmin(axis=1)
    left=PALETTE[category(v,l,s)]
    right=np.where(bad[...,None],FIRE,(227,231,234)).astype('u1')
    canvas=Image.new('RGB',(1256,964),BG)
    d=ImageDraw.Draw(canvas)
    def text(x,y,t,size,bold=False,fill=INK):
        font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        if x+d.textlength(t,font=font)>1240:
            raise ValueError('label overflow '+t)
        d.text((x,y),t,fill=fill,font=font)
    def key(x,y,col,t):
        d.rectangle((x,y+4,x+20,y+24),fill=col)
        text(x+30,y,t,21)
    pct=100*local.mean()
    text(38,20,'Where would you check this patch?',42,True)
    text(40,84,'PHerc. 139  /  w059 L0     •     1.9 mm extension     •     Growth from left to right',25,False,MUTED)
    text(39,146,f'Traces near {pct:.1f}% of the grid',29,True)
    text(664,146,'Benchmark disagreement',29,True)
    for x,data in zip((40,665),(left,right)):
        y=202
        canvas.paste(Image.fromarray(data).resize((550,550),Image.Resampling.NEAREST),(x,y))
        for i in range(1,5):
            d.line((x+i*110,y,x+i*110,y+549),fill='white',width=2)
            d.line((x,y+i*110,x+549,y+i*110),fill='white',width=2)
        for i,j in enumerate(chosen):
            ax,ay=x+i*110,y+j*110
            d.rectangle((ax+2,ay+2,ax+107,ay+107),outline=INK,width=5)
            d.rectangle((ax+7,ay+7,ax+102,ay+102),outline='white',width=2)
    key(40,767,tuple(PALETTE[2]),'Local trace')
    key(242,767,tuple(PALETTE[3]),'Trace reaches starting band')
    key(665,767,FIRE,'Wrong or uncovered by mesh test')
    text(39,814,'Boxes show the least-supported square in each column. The same five boxes appear on both maps.',22)
    text(39,854,f'20% of the grid contains {int(stat["local_expected_wrong"])} of {bad.sum()} flagged sites. Random selection averages {int(stat["random_expected_wrong"])}.',23,True)
    text(40,910,'Papyrus Ridge  •  Vesuvius Challenge / Lasagna-Fiber  •  Benchmark by M. Nestorović  •  CC BY-NC 4.0',19,False,MUTED)
    with a.out.open('xb') as dest:
        canvas.save(dest,format='PNG',optimize=True)


if __name__=='__main__':
    main()
