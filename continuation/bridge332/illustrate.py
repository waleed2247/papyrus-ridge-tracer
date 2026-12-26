"""Render the first three sites from a locally generated review, with named cuts."""
from io import BytesIO
import base64
import csv
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

def render(folder,target):
    keys={r['site']:r['papyrus'] for r in csv.DictReader((folder/'key.csv').open())}
    data=json.JSONDecoder().raw_decode((folder/'review.html').read_text().split('const cases=',1)[1])[0]
    out=Image.new('RGB',(1440,1270),'#10191c')
    draw=ImageDraw.Draw(out)
    def title(x,y,s,size=24,color='#edf3f0',bold=False):
        font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        draw.text((x,y),s,font=font,fill=color)
    title(40,27,'PHerc. 332    /    Two surfaces through the same scan',39,bold=True)
    title(40,89,'The first three review sites    •    XY cuts at the middle slice    •    White bar 0.2 mm',25,'#b4c8c9')
    for k,label in enumerate(['Sheetstack','Papyrus Ridge']):
        x=205+615*k
        title(x,151,label,26,['#ffd08a','#7fe4d4'][k],True)
        title(x+328,158,'CT on surface',19,'#c5d6d9')
    for i,r in enumerate(data[:3]):
        y=206+i*312
        title(40,y+8,r['site'],26,bold=True)
        for j,(axis,val) in enumerate(zip('XYZ',r['xyz'])):
            title(40,y+68+j*32,axis+'  '+str(val),19,'#b4c8c9')
        def decode(s):
            return Image.open(BytesIO(base64.b64decode(s))).convert('RGB')
        ct=decode(r['ct'][1])
        for k in [0,1]:
            m='AB'.index(keys[r['site']]) if k else 1-'AB'.index(keys[r['site']])
            x=205+615*k
            w,h=ct.size
            scale=300/w
            out.paste(ct.resize((300,round(h*scale)),Image.Resampling.BICUBIC),(x,y))
            for p,q in r['paths'][m][1]:
                draw.line([(x+round(a*scale),y+round(b*scale)) for a,b in [p,q]],fill=['#ffb43d','#47ead0'][k],width=2)
            draw.rectangle((x+12,y+h*scale-17,x+12+200/r['um']*scale,y+h*scale-14),'white')
            surface=decode(r['surface'][m])
            out.paste(surface.resize((265,round(265*surface.height/surface.width)),Image.Resampling.BICUBIC),(x+328,y))
        draw.line([(40,y+298),(1398,y+298)],fill='#34484c')
    title(40,1156,'These narrow CT strips need review. Neither mesh establishes the correct sheet or writing face.',22)
    title(40,1202,'Angelotti et al. · Vesuvius Challenge · 20251211183505 · CC BY-NC 4.0   /   Sheetstack by Brilliant Nodes',20,'#a8c3c5')
    out.save(target,quality=92,subsampling=0)

if __name__=='__main__':
    render(Path(sys.argv[1]),Path(sys.argv[2]))
