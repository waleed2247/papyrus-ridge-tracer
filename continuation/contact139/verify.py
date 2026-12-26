"""Verify the released blind ZIP and its correspondence to the original CSV, offline."""
from argparse import ArgumentParser
import csv
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import tifffile
from contact_ct import digest, starts

DATA = '0f34334b46186881b85afe56df83380c6488aec2f8d91583e42360045666e384'


def verify(source,archive,lock):
    if digest(source.read_bytes())!=DATA:
        raise ValueError('Unexpected input CSV')
    info = json.loads(lock.read_bytes())
    if digest(archive.read_bytes())!=info['zip_sha256']:
        raise ValueError('Unexpected archive')
    files = {f'{i:02d}.tifxyz/'+n for i in range(1,13) for n in ('x.tif','y.tif','z.tif','meta.json')}
    files.update(['README.md','response.csv','SHA256SUMS'])
    xyz_keys = {}
    with ZipFile(archive) as z:
        if sorted(z.namelist())!=sorted(files) or z.testzip() is not None:
            raise ValueError('Unexpected archive contents')
        hashes = ''.join(digest(z.read(n))+'  '+n+'\n' for n in sorted(files-{'SHA256SUMS'}))
        if z.read('SHA256SUMS').decode()!=hashes:
            raise ValueError('Bad inner manifest')
        sheet = list(csv.reader(z.read('response.csv').decode().splitlines()))
        if sheet[1:]!=[[str(i)]+['']*6 for i in range(1,13)]:
            raise ValueError('Nonempty or incomplete score sheet')
        for i,center in enumerate(starts(source),1):
            sub = f'{i:02d}.tifxyz/'
            meta = json.loads(z.read(sub+'meta.json'))
            q = np.stack([tifffile.imread(BytesIO(z.read(sub+k+'.tif'))) for k in 'xyz'],-1)
            good = (q>0).all(-1)
            if (q.shape!=(121,121,3) or q.dtype!=np.dtype('<f4') or
                    not np.array_equal(q[60,60],center) or not np.isfinite(q).all() or
                    not np.all(q[~good]==-1) or meta['scale']!=[.2,.2] or
                    meta['format']!='tifxyz' or meta['volume']!='20250728140407'):
                raise ValueError('Unexpected tifxyz in '+sub)
            xyz = q[good].astype(float)
            if (meta['bbox']!=[xyz.min(0).tolist(),xyz.max(0).tolist()] or
                    np.max(np.linalg.norm(xyz-center,axis=1))>300.005):
                raise ValueError('Invalid support in '+sub)
            xyz_keys[sub[:-1]]=digest(q.tobytes())
    if xyz_keys!=info['xyz_sha256']:
        raise ValueError('Recovered XYZ differs from the public commitment')
    print('Verified all 12 grids, starts and file hashes. No fibre outcomes were scored.')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('archive',type=Path)
    p.add_argument('--lock',type=Path,default=Path(__file__).with_name('lock.json'))
    a=p.parse_args()
    verify(a.source,a.archive,a.lock)
