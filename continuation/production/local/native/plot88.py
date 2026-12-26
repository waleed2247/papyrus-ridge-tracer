"""Render the 88-case native PHerc. 332 result from the public count table."""
import csv
import html
from pathlib import Path

root=Path(__file__).resolve().parent
data=list(csv.DictReader((root/'confirmation88/paired.csv').open()))
assert len(data)==88
ranked=sorted((r for r in data if int(r['fixed'])+int(r['damaged'])>0),
              key=lambda r:-int(r['net_fixed']))
unchanged=88-len(ranked)
ink='#173340'
teal='#007c73'
red='#b74420'
h=242+len(ranked)*31
out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 930 {h}" width="930" height="{h}" font-family="DejaVu Sans, sans-serif"><rect width="100%" height="100%" fill="white"/>']


def text(x,y,s,size=17,color=ink,weight=400,anchor='start'):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{weight}">{html.escape(str(s))}</text>')


def bar(x,y,w,tint):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="12" fill="{tint}"/>')


text(26,39,'Where native smoothing helped and hurt',29,ink,700)
text(26,75,'PHerc. 332   /   All 88 short extensions   /   1,600 new reference sites per patch',19)
text(26,107,f'{unchanged} patches had no label changes. Every patch with a change is listed below.',17)
for x,s,col in [(26,'Patch',ink),(322,'New errors',red),(544,'Errors fixed',teal),(811,'Net saved',ink)]:
    text(x,150,s,17,col,700)
for i,row in enumerate(ranked):
    y=182+i*31
    p,n=int(row['fixed']),int(row['damaged'])
    if i%2==0:
        out.append(f'<rect x="20" y="{y-21}" width="888" height="30" fill="#f1f6f6"/>')
    text(27,y,row['case'])
    bar(480-n*5,y-12,n*5,red)
    bar(481,y-12,p*5,teal)
    text(469-n*5,y,n,16,red,400,'end')
    text(492+p*5,y,p,16,teal)
    text(879,y,f'{p-n:+d}',17,teal if p>n else red if p<n else ink,700,'end')
out.append(f'<path d="M480 162V{h-77}" stroke="#87979f" stroke-width="1"/>')
text(26,h-43,'Counts compare with the original GrowPatch output using the same mesh reference.',17)
text(26,h-17,'A change in reference agreement does not establish physical sheet identity.',16)
out.append('</svg>')
print('\n'.join(out))
