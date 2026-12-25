"""Export a reviewer's approved-only TIFXYZ sheet and input masks for one PHerc0139 case."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from generate_cases import check_source, digest, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream',type=Path)
    parser.add_argument('cases',type=Path)
    parser.add_argument('name')
    parser.add_argument('out',type=Path)
    a = parser.parse_args()
    pins = check_source(a.upstream)
    rows = metadata(a.upstream)
    if a.name not in rows:
        parser.error('unknown case name')
    if a.out.exists():
        parser.error('use a fresh output directory')
    d = a.cases / a.name
    info = rows[a.name]['case']
    if json.loads((d/'case.json').read_text()) != info:
        parser.error('case metadata mismatch')
    with np.load(d/'arrays.npz', allow_pickle=False) as data:
        if digest(data) != pins['cases'][a.name]:
            parser.error('case hash mismatch')
        P, K, S = data['P'], data['K'], data['S']
    sys.path[:0] = [str(a.upstream), str(a.upstream/'benchmark')]
    import bench
    bench.user_inputs(d,info,a.out)
    sheet = a.out/'sheet.tifxyz'
    (a.out/'sheet').rename(sheet)
    Q, valid, _ = bench.tifxyz.read(sheet)
    np.testing.assert_array_equal(valid,K)
    np.testing.assert_array_equal(Q,np.where(K[...,None],P,-1))
    for filename,mask in [('known.png',K),('area.png',S)]:
        with Image.open(a.out/filename) as image:
            np.testing.assert_array_equal(np.asarray(image),mask.astype('u1')*255)
    print(f'Exported {int(K.sum())} approved cells and {int(S.sum())} withheld positions to {a.out}')


if __name__ == '__main__':
    main()
