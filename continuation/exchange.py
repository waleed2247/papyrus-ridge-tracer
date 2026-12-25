"""Exchange PHerc0139 predictions on the benchmark grid with a TIFXYZ reviewer."""
import argparse
from pathlib import Path
import sys

import numpy as np
from generate_cases import check_source, digest, metadata


def validate(q, v, p, k, s):
    if (q.shape != p.shape or v.shape != k.shape or v.dtype != bool
            or not np.isfinite(q).all() or not (q[v]>0).all()
            or not (q[~v]==-1).all()):
        raise ValueError('Expected positive XYZ or exactly (-1,-1,-1) per cell')
    if not v[k].all() or not np.array_equal(q[k],p[k]) or (v & ~(k | s)).any():
        raise ValueError('Use the original approved cells, orientation and target area')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['to-tif','from-tif'])
    cli.add_argument('upstream',type=Path)
    cli.add_argument('cases',type=Path)
    cli.add_argument('name')
    cli.add_argument('source',type=Path)
    cli.add_argument('destination',type=Path)
    a = cli.parse_args()
    pins = check_source(a.upstream)
    if a.name not in metadata(a.upstream):
        cli.error('Unknown case')
    with np.load(a.cases/a.name/'arrays.npz',allow_pickle=False) as z:
        if digest(z)!=pins['cases'][a.name]:
            cli.error('Unexpected case arrays')
        p,k,s = z['P'],z['K'],z['S']
    sys.path.insert(0,str(a.upstream))
    from surfnet.common import tifxyz
    meta = dict(volume='20250728140407',scale=[9.362/47.46]*2)
    if a.action == 'to-tif':
        if a.destination.exists():
            cli.error('Use a fresh surface directory')
        with np.load(a.source/(a.name+'.npz'),allow_pickle=False) as source:
            q,v = source['Q'],source['VQ']
        validate(q,v,p,k,s)
        tifxyz.write(a.destination,q,v,meta)
        xyz,valid,m = tifxyz.read(a.destination)
        np.testing.assert_array_equal(valid,v)
        np.testing.assert_array_equal(xyz,q)
        if m['volume'] != meta['volume'] or m['scale'] != meta['scale']:
            raise ValueError('Metadata failed round trip')
    else:
        q,v,m = tifxyz.read(a.source)
        if 'volume' in m and str(m['volume']) != meta['volume']:
            raise ValueError('Wrong volume')
        if 'scale' in m and not np.allclose(m['scale'],meta['scale'],rtol=1e-5,atol=0):
            raise ValueError('Wrong grid scale')
        validate(q,v,p,k,s)
        a.destination.mkdir(exist_ok=True,parents=True)
        with (a.destination/(a.name+'.npz')).open('xb') as f:
            np.savez_compressed(f,Q=q.astype('f4'),VQ=v)
    print(a.name, int(v[s].sum()),'of',int(s.sum()),'target cells filled')


if __name__=='__main__':
    main()
