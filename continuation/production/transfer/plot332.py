"""Render the direction and magnitude of the paired changes from scores only."""
from argparse import ArgumentParser
from pathlib import Path
from html import escape
from audit332 import review, records


def figure(folder):
    review(folder)
    rows=records(folder/'paired.csv')
    totals={r['cohort']:r for r in records(folder/'summary.csv')}
    ink='#142e37'
    muted='#49636b'
    plus='#087666'
    minus='#b03824'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="1460" viewBox="0 0 1060 1460" font-family="DejaVu Sans, sans-serif">',
         '<title>PHerc. 332 • How each proposed edit altered errors and connected reference area</title>',
         '<rect width="1060" height="1460" fill="#fafbf8"/>']
    add=svg.append

    def label(x,y,s,size=15,color=ink,bold=False,align='start'):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{align}">{escape(str(s))}</text>')

    label(26,46,'Does the same correction help on a second scroll?',31,bold=True)
    label(1034,44,'PHerc. 332',19,muted,True,'end')
    label(26,78,'Each line compares one registered GrowPatch mesh with its smooth edit. Right of zero is better.',18)
    label(26,105,'Both panels include every target site. Bars use a common linear scale within each column.',16,muted)
    label(26,149,'Window',17,bold=True)
    label(374,149,'Net errors removed',18,bold=True,align='middle')
    label(812,149,'Connected area gained (mm²)',18,bold=True,align='middle')
    gains=[(int(r['fixed'])-int(r['damaged']),float(r['delta_mm2'])) for r in rows]
    span=[max(1e-10,max(abs(d[j]) for d in gains)) for j in (0,1)]
    y=168
    for i,(r,d) in enumerate(zip(rows,gains,strict=True)):
        if i in (0,10):
            s=totals['atlas' if i==0 else 'graph']
            name='10 ATLAS windows' if i==0 else '43 graph windows'
            add(f'<rect x="20" y="{y}" width="1020" height="35" rx="4" fill="#deebe7"/>')
            label(29,y+24,name,17,bold=True)
            label(374,y+24,f"{int(s['fixed'])-int(s['damaged']):+,d} total",17,bold=True,align='middle')
            label(812,y+24,f"{float(s['delta_mm2']):+.4f} total",17,bold=True,align='middle')
            y+=54
        label(28,y,r['case'],14,ink)
        for j,x in enumerate((374,812)):
            val=d[j]
            width=abs(val)*128/span[j]
            c=minus if val<0 else plus
            add(f'<path d="M{x-129} {y-5}h258" stroke="#e3ebe9"/>')
            add(f'<path d="M{x} {y-15}v21" stroke="#879c9c"/>')
            if val:
                add(f'<rect x="{x-width if val<0 else x}" y="{y-11}" width="{width}" height="11" fill="{c}"/>')
            else:
                add(f'<circle cx="{x}" cy="{y-5}" r="3" fill="{muted}"/>')
            value=f'{val:+d}' if j==0 else f'{val:+.4f}'
            label(x+(186 if j==0 else 218),y,value if val else '0',14,c if val else muted,False,'end')
        y+=21
        if i==9:
            y+=3
    label(26,1417,'Errors include uncovered and distant sites. Connected area is measured on the reference mesh.',16,muted)
    label(26,1443,'PHerc. 332   ·   Vesuvius Challenge / ESRF   ·   ATLAS-30K and graph surfaces   ·   CC BY-NC 4.0',14,muted)
    add('</svg>')
    return '\n'.join(svg)+'\n'


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('scores',type=Path)
    cli.add_argument('destination',type=Path)
    args=cli.parse_args()
    with args.destination.open('x') as f:
        f.write(figure(args.scores))
