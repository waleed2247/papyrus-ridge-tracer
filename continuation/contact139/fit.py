"""Rebuild one locked proposal at each of the twelve starts, without reference labels."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
from uuid import UUID

import numpy as np
import tifffile

from contact_ct import digest,starts,load
from surface import model, R, PITCH, STEP

DATA = '0f34334b46186881b85afe56df83380c6488aec2f8d91583e42360045666e384'
PINS = ('556e0fe93885d80b029af0bc560b63eaeb11e7871f96e2ff5e7d5f1f1ff2d6db',
        '8d41af87b3dbf6ba9ee01082127bf790d58ea9967bc29e74670e38d30a4c512d')
SCAN = '20250728140407'


def pin(path,value):
    b = path.read_bytes()
    if digest(b)!=value:
        raise ValueError('Changed input '+str(path))
    return b


def check_write(folder,seed,xyz):
    valid = (xyz>0).all(-1)
    if (xyz.shape!=(121,121,3) or xyz.dtype!=np.dtype('<f4') or
            not np.array_equal(xyz[R,R],seed) or not np.all(xyz[~valid]==-1)):
        raise ValueError('Invalid output')
    xy = xyz[valid].astype(float)
    if not np.isfinite(xy).all() or np.max(np.linalg.norm(xy-seed,axis=1))>300.005:
        raise ValueError('Out of bounds')
    key = digest(xyz.tobytes())
    meta = dict(format='tifxyz',type='seg',uuid=str(UUID(hex=key[:32],version=4)),
                name=folder.stem,volume=SCAN,scale=[1/STEP]*2,
                bbox=[xy.min(0).tolist(),xy.max(0).tolist()])
    folder.mkdir()
    (folder/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    for j,a in enumerate('xyz'):
        tifffile.imwrite(folder/(a+'.tif'),xyz[...,j],metadata=None,photometric='minisblack')
    q = np.stack([tifffile.imread(folder/(a+'.tif')) for a in 'xyz'],-1)
    if q.tobytes()!=xyz.tobytes():
        raise ValueError('Export changed')
    return key


def run(source,data,out):
    pin(source,DATA)
    points = starts(source)
    pins = [json.loads(pin(data/f'ct139_l{level}.json',v)) for level,v in enumerate(PINS)]
    out.mkdir()
    root = out/'patches'
    root.mkdir()
    results = []
    for nr,seed in enumerate(points,1):
        print(f'Fitting {nr:02d}',flush=True)
        coarse = load(data/'cache',seed,level=1,pins=pins[1])
        fine = load(data/'cache',seed,level=0,pins=pins[0])
        q,stats = model(seed,coarse,fine)
        del coarse,fine
        name = f'{nr:02d}.tifxyz'
        key = check_write(root/name,seed,q)
        results.append(dict(nr=nr,patch=name,xyz_sha256=key,**stats))
    order = sorted(range(len(results)),key=lambda j:(-results[j]['change90_vox'],j))
    for j,r in enumerate(results):
        r['priority'] = order.index(j)+1
        r['first_four'] = int(r['priority']<=4)
        r['change90_um'] = round(r['change90_vox']*PITCH,3)
    with (out/'audit.csv').open('x',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(results[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    for arg in ('source','data','out'):
        cli.add_argument(arg,type=Path)
    args = cli.parse_args()
    run(args.source,args.data,args.out)
