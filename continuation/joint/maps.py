"""Draw paired reference-position maps, including the stronger fixed baseline."""
from argparse import ArgumentParser
from pathlib import Path
import sys
import numpy as np

from replay import ROOT, EXT, SPACING, digest, json, rows
from report import check


def draw(work,out):
    import torch
    torch.set_num_threads(1)
    expected = json.loads((ROOT/'benchmark_pins.json').read_bytes())['files']
    for f in ('surfnet/common/geometry.py','surfnet/eval/score_gpu.py','surfnet/infer/surface.py'):
        if digest((work/'solver'/f).read_bytes())!=expected[f]:
            raise ValueError('changed scorer')
    sys.path.insert(0,str(work/'solver'))
    from surfnet.eval.score_gpu import score_surface
    from surfnet.infer.surface import normals
    selected,pins = check(out)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="966" height="904" viewBox="0 0 966 904">',
           '<title>All growth positions in the three paired examples, PHerc. 332</title>',
           '<rect width="100%" height="100%" fill="#f6f8fa"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#142f45">']
    def text(x,y,s,size=16,w=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}">{s}</text>')
    text(28,39,'PHerc. 332   /   Where each surface misses the reference',24,700)
    colors=['#b7dddb','#af3d28','#283955']
    for i,(color,word) in enumerate(zip(colors,['Within tolerance','Distant','Uncovered'])):
        x=28+i*200
        svg.append(f'<rect x="{x}" y="63" width="17" height="17" fill="{color}"/>')
        text(x+25,78,word,15)
    text(620,78,'Growth starts at each left edge',15)
    for j,h in enumerate(['Prior CT','Fixed wide','Joint CT']):
        text(239+239*j,120,h,19,700)
    for i,r in enumerate(selected):
        name = r['patch']
        y = 140+241*i
        with np.load(work/r['group']/name/'arrays.npz') as src:
            p,v,s = src['P'],src['V'],src['S']
        manifest={'l':'next4500','n':'next5500','a45':'atlas4500','a55':'atlas5500'}
        row, = [t for t in rows(EXT/(manifest[r['group']]+'.csv')) if t['case']==name]
        if digest(p.tobytes())!=row['digest']:
            raise ValueError('wrong reference')
        n=normals(torch.tensor(p,dtype=torch.float64),torch.tensor(v),None).numpy()
        text(28,y+77,['Largest gain','Median change','Largest loss'][i],18,700)
        text(28,y+104,name,15)
        text(28,y+130,'Joint vs prior CT',14)
        with np.load(out/(name+'.npz')) as src:
            for j,m in enumerate(['pilot','wide','joint']):
                x = 239+239*j
                q=src[m]
                if digest(q.tobytes())!=pins[name][m]:
                    raise ValueError('wrong mesh')
                z=score_surface(p.astype(float),n,v,v,s,q.astype(float),v,device='cpu',chunk=200,max_points=1)
                code=np.where(z['covered'][s],(np.abs(z['error'][s])>=SPACING/2).astype(int),2).reshape(40,40)
                if np.sum(code==1)!=r[m+'_distant'] or np.sum(code==2)!=r[m+'_uncovered']:
                    raise ValueError('inconsistent map')
                svg.append(f'<rect x="{x}" y="{y}" width="200" height="200" fill="{colors[0]}"/>')
                for k in (1,2):
                    path=[]
                    for a,b in enumerate(code):
                        edges = np.flatnonzero(np.diff(np.r_[False,b==k,False]))
                        for u,t in edges.reshape(-1,2):
                            path.append(f'M{x+5*u} {y+5*a}h{5*(t-u)}v5H{x+5*u}z')
                    if path:
                        d=''.join(path)
                        svg.append(f'<path d="{d}" fill="{colors[k]}"/>')
                text(x,y+221,f"{np.sum(code>0):,} / 1,600 outside",15)
    text(28,882,'Each square represents the same grid of reference positions in its row. This compares geometry only.',15)
    svg.append('</g></svg>')
    (out/'maps.svg').write_text('\n'.join(svg)+'\n')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('out',type=Path)
    a=parser.parse_args()
    draw(a.work.resolve(),a.out.resolve())
