"""Compare candidate centrelines to existing coordinates. No correctness claim."""
import csv
import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import tifffile

import bench
import select_regions

def sites():
    with (Path(__file__).parent/'regions.csv').open() as f:
        for r in csv.DictReader(f):
            yield r

def raw(cache):
    table=list(sites())
    for a in select_regions.PINS:
        with ZipFile(select_regions.get(cache,a)) as z:
            for name in sorted(x for x in z.namelist() if x.endswith('/meta.json')):
                page=json.loads(z.read(name))['uuid']
                rows=[r for r in table if r['page']==page]
                if not rows:
                    continue
                def read(k):
                    return tifffile.imread(BytesIO(z.read(name[:-9]+k+'.tif')))
                xyz=np.stack([read(k) for k in 'xyz'],-1)
                mask=read('mask')
                for r in rows:
                    y,l,h=[int(r[k]) for k in ['row','left_col','right_col']]
                    p=xyz[y,l:h+1].astype(float)
                    if not (mask[y,l] and mask[y,h]) or mask[y,l+1:h].any():
                        raise ValueError('mask mismatch')
                    yield r,p

def verify(out,k,f):
    folder=out/(k+'.tifxyz')
    if not f['valid']:
        if folder.exists():
            raise ValueError('exported refusal')
        return
    meta=json.loads((folder/'meta.json').read_text())
    g=np.stack([tifffile.imread(folder/(c+'.tif')) for c in 'xyz'],-1)
    if (meta['volume']!='20251211183505' or meta['scale']!=[.125,.125] or
        not np.array_equal(f['surface'],g) or not np.allclose(g[len(g)//2,[0,-1]],f['pair'],atol=.002,rtol=0)):
        raise ValueError('geometry changed')

def compare(cache,out,target):
    bench.lock(out,True)
    rows=[]
    for r,p in raw(cache):
        k=r['site']
        with np.load(out/(k+'.npz')) as f:
            verify(out,k,f)
            if not np.allclose(p[[0,-1]],f['pair'],rtol=0,atol=.00001):
                raise ValueError('different endpoints')
            mx,avg=bench.error(p,f['bridge'])
            rows.append(dict(site=k,page=r['page'],valid=int(f['valid']),stable=int(f['stable']),
                             delta_max_um=round(float(mx),3) if f['valid'] else '',
                             delta_mean_um=round(float(avg),3) if f['valid'] else ''))
    if len(rows)!=166:
        raise ValueError('incomplete')
    with target.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('exported',sum(r['valid'] for r in rows),'stable',sum(r['stable'] for r in rows))
    print('max difference quartiles in microns',np.percentile([r['delta_max_um'] for r in rows if r['valid']],[25,50,75]))
    print('over 38',sum(r['valid'] and r['delta_max_um']>38 for r in rows))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ['cache','out','target']:
        cli.add_argument(k,type=Path)
    compare(**vars(cli.parse_args()))
