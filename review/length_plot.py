"""A dependency-light SVG of refined path lengths at both review budgets."""
import argparse
from html import escape
from pathlib import Path
from math import log

import numpy as np

from length_tables import read, S5


def plot(rows):
    ink, muted, grid = '#112f40','#496273','#d3dfe3'
    whole, crop = '#315da5','#007567'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1340" height="1100" viewBox="0 0 1340 1100">',
           '<title>Scroll 5 path lengths and strict matches</title>',
           '<desc>Each line shows the tenth to ninetieth percentile. The central box marks the interquartile range, with a median bar. Tables report passing paths and summed arc length of passes.</desc>',
           '<rect width="1340" height="1100" fill="#ffffff"/>',
           '<g font-family="DejaVu Sans,Arial,sans-serif">']

    def text(x,y,s,size=16,weight=400,color=ink,anchor='start'):
        svg.append(f'<text x="{x:.2f}" y="{y}" fill="{color}" font-weight="{weight}" '
                   f'font-size="{size}" text-anchor="{anchor}">{escape(str(s))}</text>')

    def line(x1,y1,x2,y2,color=grid,width=1.):
        svg.append(f'<line x1="{x1:.2f}" x2="{x2:.2f}" y1="{y1}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')

    def rect(x,y,w,h,color):
        svg.append(f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{h}" fill="{color}"/>')

    def position(offset,value):
        return offset + 320*log(value/45)/log(620/45)

    text(32,47,'How long are the Scroll 5 suggestions?',32,700)
    text(32,82,'Subvoxel geometry in voxels, logarithmic scales. Bars show the middle 50%, lines the middle 80%, ticks the median.',17,400,muted)
    text(32,117,'Detector and path',17,700)
    text(404,117,'Endpoint span',17,700,anchor='middle')
    text(807,117,'Polyline arc',17,700,anchor='middle')
    text(1094,117,'Strict hits',17,700,anchor='end')
    text(1300,117,'Arc of hits',17,700,anchor='end')
    line(30,130,1308,130,ink,2.)
    blocks = [(group,budget) for group in S5 for budget in (10,50)]
    for j,(group,budget) in enumerate(blocks):
        y=143+225*j
        desc = '256³ held out   ·   2 cubes' if group==S5[0] else '512³ cross-scroll   ·   3 cubes'
        rect(30,y,1278,34,'#edf3f5')
        text(42,y+23,f'{desc}     /     Up to {budget} per cube',17,700)
        for offset in (246,649):
            for tick in (50,75,100,150,250,400,600):
                x=position(offset,tick)
                line(x,y+64,x,y+208)
                text(x,y+56,tick,14,400,muted,'middle')
        for k,(d,m) in enumerate([('native','whole'),('native','scan'),('three','whole'),('three','scan')]):
            row=[r for r in rows if r['cohort']==group and r['detector']==d
                 and r['method']==m and r['rank']<=budget]
            center=y+82+k*36
            color=whole if m=='whole' else crop
            name=('Native' if d=='native' else 'Three-axis')+(' whole' if m=='whole' else ' scan')
            text(42,center+6,name,17,600,color)
            for offset,key in ((246,'span'),(649,'arc')):
                values=np.percentile([r[key] for r in row],[10,25,50,75,90])
                lo,a,mid,b,hi=[position(offset,v) for v in values]
                line(lo,center,hi,center,color,2.5)
                for end in (lo,hi):
                    line(end,center-4,end,center+4,color,2)
                rect(a,center-7,max(1,b-a),14,color)
                line(mid,center-10,mid,center+10,ink,2.5)
            hits=[r for r in row if r['strict']]
            text(1094,center+6,f'{len(hits)} / {len(row)}',17,600,ink,'end')
            text(1300,center+6,f"{sum(r['arc'] for r in hits):,.0f}",17,600,ink,'end')
    line(30,1044,1308,1044)
    text(32,1078,'At the 50 cap, native supplies 85 and three-axis 99 suggestions on 256³. See the equal-count results before comparing totals.',16,400,muted)
    svg += ['</g>','</svg>']
    return '\n'.join(svg)+'\n'


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',type=Path)
    parser.add_argument('output', type=Path)
    args=parser.parse_args()
    with args.output.open('x') as out:
        out.write(plot(read(args.paths)))
