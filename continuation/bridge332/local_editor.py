"""Generate a private, offline PHerc. 332 editor from ordered native XYZ guides."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

import volume
from clockbuild import make_item,geometry

HERE=Path(__file__).parent

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f)
        if next(rows,[])!=['x','y','z']:
            raise ValueError('expected the header x,y,z')
        p=np.array(list(rows),float)
    if p.ndim!=2 or p.shape[1]!=3 or not 2<=len(p)<=33 or not np.isfinite(p).all():
        raise ValueError('use 2 to 33 finite XYZ points')
    return p

def build(anchors,cache,out):
    p=read(anchors)
    pairs=[p[j:j+2] for j in range(len(p)-1)]
    need={k for pair in pairs for k in volume.keys(geometry(pair)[2])}
    pins=volume.preload(cache,need,8)
    parts=[]
    for pair in pairs:
        panel,meta=make_item(pair,cache,pins)['guided']
        v=geometry(pair)[1]
        parts.append(dict(**panel,**meta,v=v.tolist()))
    template=(HERE/'editor.html').read_text()
    if template.count('/*SECTIONS*/null')!=1:
        raise ValueError('wrong editor template')
    data=json.dumps(parts,separators=(',',':'),allow_nan=False)
    with out.open('x',encoding='utf8') as f:
        f.write(template.replace('/*SECTIONS*/null',data))
    print(len(parts),'sections',sum(m['fallback'] for m in parts),'unsupported CT fits replaced by straight suggestions')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('anchors','cache','out'):
        parser.add_argument(name,type=Path)
    build(**vars(parser.parse_args()))
