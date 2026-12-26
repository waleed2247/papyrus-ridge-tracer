"""Draw categorical labels from the public tables and masks, without scan imagery."""
from argparse import ArgumentParser
from base64 import b64encode
from html import escape
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from check import HERE, masks, rows, verify

INK='#112f3c'
GRAY='#45616b'
TEAL='#007867'
HARM='#bd3753'


def panel(values):
    out=BytesIO()
    im=Image.fromarray(values.astype('uint8')).convert('P')
    im.putpalette([232,239,240, 194,91,39, 2,132,113, 196,44,91])
    im.save(out,format='PNG')
    return b64encode(out.getvalue()).decode('ascii')


def figure(folder):
    verify(folder,'ABCDE')
    data=masks(folder)
    table=rows(folder,'paired.csv')
    add=[]
    def rect(x,y,w,h,color):
        add.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
    def text(x,y,value,sz=20,color=INK,bold=0):
        add.append(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{color}" font-family="DejaVu Sans, sans-serif" font-weight="{700 if bold else 400}">{escape(value)}</text>')
    add.append('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1376" height="994" viewBox="0 0 1376 994">')
    add.append('<title>Local changes on two PHerc. 139 extensions</title>')
    rect(0,0,1376,994,'white')
    text(32,49,'Where did the local repair help?',38,INK,1)
    text(1115,47,'PHerc. 139',30,TEAL,1)
    text(32,91,'Two of five extensions changed. These maps show the first 80 of 320 growth columns, enlarged 2×.',23,GRAY)
    for i,(letter,label) in enumerate((('A','w056  ·  L0'),('E','w058  ·  L1'))):
        x=32+i*672
        pair,=[r for r in table if r['trial']==letter]
        gp,sm,new,changed,seam=data[letter]
        fixed=sm&~new
        harm=~sm&new
        if (fixed|harm)[:,80:].any():
            raise ValueError('hidden changes')
        text(x,148,label,26,INK,1)
        diff=float(pair['local_connected_mm2'])-float(pair['smooth_connected_mm2'])
        text(x+295,147,f'+{diff:.3f} mm² connected area',21,TEAL,1)
        for j,(mask,name) in enumerate(((sm,'GrowPatch + smooth'),(new,'After local repair'),
                  (2*fixed+3*harm,'What changed'))):
            y=199+217*j
            text(x,y,name,21,INK,1)
            sub=mask[:,:80].T
            if j<2:
                text(x+440,y,f'{int(sub.sum()):,} errors',20,GRAY)
            else:
                text(x+295,y,f'{int(fixed.sum()):,} fixed',20,TEAL,1)
                text(x+475,y,f'{int(harm.sum())} harmed',20,HARM,1)
            add.append(f'<image x="{x}" y="{y+13}" width="640" height="160" style="image-rendering:pixelated" xlink:href="data:image/png;base64,{panel(sub)}"/>')
    for x,c,lab in ((32,'#c25b27','Outside tolerance or uncovered'),(501,'#028471','Brought inside tolerance'),(883,'#c42c5b','New errors')):
        rect(x,841,21,21,c)
        text(x+33,860,lab,21,INK)
    text(32,905,'Growth runs down from the checked strip. Each map spans about 15.2 mm across and 3.8 mm down.',21,GRAY)
    text(32,939,'Both full extensions still failed the 10% cutoff. The scores measure agreement with a public mesh.',21,GRAY)
    text(32,976,'Papyrus Ridge   /   RectoLocalScrollSolvers   /   Vesuvius Challenge • ESRF   /   CC BY-NC 4.0',17,GRAY)
    add.append('</svg>')
    return '\n'.join(add)+'\n'


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    with p.parse_args().out.open('x') as f:
        f.write(figure(HERE/'original'))
