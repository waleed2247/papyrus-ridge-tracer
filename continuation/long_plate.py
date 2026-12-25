"""Render registered CT textures for all five 320-cell PHerc0139 extensions."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates

from plate import INK, MUTED, PAPER, PITCH, compact, label, load_case, window


def samples(ct, xyz, lo, factor):
    zyx = (xyz[...,::-1]-(factor-1)/2)/factor-lo
    return map_coordinates(ct,np.moveaxis(zyx,-1,0),order=1,mode='constant',
                           output=np.float32,cval=np.nan)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('cases','cache','pred','out'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--pins',type=Path)
    a=parser.parse_args()
    if a.pins:
        a.pins=json.loads(a.pins.read_text())
    names=sorted(p.stem for p in a.pred.glob('*_extend_*_s320__*.npz'))
    if len(names)!=5:
        raise ValueError('expected all five 320-cell predictions')
    width = 210
    page=Image.new('RGB',(1240,765),PAPER)
    d=ImageDraw.Draw(page)
    label(d,(24,15),'CT sampled along all five 15.2 mm extensions',34,True)
    label(d,(24,66),'PHerc. 139    /    320 × 320 cells per patch    /    Extension proceeds from left to right',21)
    label(d,(22,204),'Reference',18,True)
    label(d,(22,234),'mesh',18,True)
    label(d,(22,479),'Predicted',18,True)
    label(d,(22,509),'surface',18,True)
    for i,name in enumerate(names):
        band,p,q,valid,ct,lo,factor=load_case(a,name)
        coords=np.stack([p,q])
        values=samples(ct,coords,lo,factor)
        values[1,~valid]=np.nan
        good=np.isfinite(values)
        colors=np.zeros(values.shape,dtype='u1')
        colors[good]=window(values[good])
        left=147+i*(width+8)
        tag=name.split('__')[0].split('_')[-1]
        loc=name.split('__')[-1]
        label(d,(left,113),f'{tag}   /   {loc}',19,True)
        for j,img in enumerate(colors):
            y=148+j*267
            rgb=np.repeat(img[...,None],3,axis=2)
            rgb[~good[j]]=(21,47,66)
            page.paste(Image.fromarray(rgb).resize((width,width),Image.Resampling.BILINEAR),(left,y))
            fraction=100*good[j].mean()
            label(d,(left,y+width+6),f'{fraction:.2f}% sampled',17,False,MUTED)
        print(name,good.mean((1,2)))
    label(d,(24,672),f'Navy marks absent surface or CT outside the crop. Each pair shares a contrast window. CT pitch {PITCH*factor:.3f} µm.',19)
    label(d,(24,719),'CT by G. Angelotti et al.   ·   Mesh via Vesuvius Challenge   ·   Benchmark by M. Nestorović   ·   CC BY-NC 4.0',18,False,MUTED)
    with a.out.open('xb') as f:
        compact(page,gray=8).save(f,format='PNG',optimize=True)


if __name__=='__main__':
    main()
