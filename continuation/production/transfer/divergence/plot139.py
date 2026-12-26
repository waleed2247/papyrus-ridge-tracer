"""Render categorical errors only. No CT or mesh coordinates."""
from argparse import ArgumentParser
from html import escape
from pathlib import Path
from prefix139 import HERE, ORDER, maps, records, require

DARK='#103641'
SECOND='#43606a'
TEAL='#0a7161'
RED='#ad3c25'
PAL=['#c2e2dc','#db532c','#65538d']


def plot():
    data=[r for r in records(HERE/'local139.csv') if r['method']=='wide']
    base,ct=maps('direct.svg'),maps('errors.svg')
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="842" viewBox="0 0 1050 842">',
         '<title>Early disagreement on five PHerc. 139 extensions</title>',
         '<rect width="1050" height="842" fill="white"/>']
    def txt(x,y,label,size=18,weight=400,color=DARK):
        svg.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(label))}</text>')
    def box(x,y,w,h,color):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
    txt(26,40,'Which surface went wrong at the first split?',31,700)
    txt(856,39,'PHerc. 139',22,700,TEAL)
    txt(26,74,'Each square shows the same 11 × 11 reference sites. Counts give errors out of 121.',19,400,SECOND)
    for x,label in zip((27,246,471,712),('Window','Wide CT','GrowPatch','GrowPatch + smooth')):
        txt(x,122,label,21,700)
    for i,(name,row) in enumerate(zip(ORDER,data,strict=True)):
        require(name==row['case'] and row['crossed']=='1','unexpected location')
        y=138+115*i
        box(20,y,1010,113,'#f3f7f8' if i%2==0 else '#ffffff')
        r,c=int(row['row']),int(row['col'])-40
        txt(32,y+41,row['trial']+'   '+name.split('__')[0].split('_')[1]+' '+name[-2:],22,700)
        txt(32,y+72,'Gap  '+format(float(row['gap']),'.2f')+' vox',16,400,SECOND)
        for x,k,frame in [(246,'ct',ct[sorted(ORDER).index(name),1]),
                          (471,'gp',base[i,0]),(712,'smooth',base[i,2])]:
            grid=frame[r-5:r+6,c-5:c+6]
            n=int((grid!=0).sum())
            require(grid.shape==(11,11) and n==int(row[k+'_bad']),'label mismatch')
            for j,line in enumerate(grid):
                a=0
                for b in range(1,12):
                    if b==11 or line[b]!=line[a]:
                        box(x+8*a,y+13+8*j,8*(b-a),8,PAL[line[a]])
                        a=b
            txt(x+103,y+65,n,23,700,RED if n else TEAL)
    for x,label,col in zip((27,264,476),('Within tolerance','Too far away','Uncovered'),PAL):
        box(x,731,17,17,col)
        txt(x+26,746,label,17,500)
    txt(26,786,'First 40 growth columns only. A split points to a place to inspect. Either surface can be closer.',18,500)
    txt(26,818,'Reference agreement  ·  RectoLocalScrollSolvers  ·  Vesuvius Challenge / ESRF  ·  CC BY-NC 4.0',15,400,SECOND)
    return '\n'.join([*svg,'</svg>'])+'\n'


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    with cli.parse_args().out.open('x') as f:
        f.write(plot())
