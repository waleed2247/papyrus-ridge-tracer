"""Synthetic checks. Add --replay FITS PAIRS to check all 43 saved fits."""
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import tifffile

from locate import locate,run


class Locate(unittest.TestCase):
    def setUp(self):
        i,j = np.indices((20,30),dtype='f')
        self.q = np.stack([i,j,np.ones_like(i)],axis=-1)
        self.b = self.q.copy()
        self.b[:,15:,2] += 7
        self.b[:,20:,2] += 2

    def test_crossing(self):
        r = locate(self.q,self.b,6,12)
        self.assertEqual((r['row'],r['col'],r['median_gap_voxels']),(5,15,7))
        self.assertTrue(r['crossed'])
        self.assertEqual(r['first']['xyz'],[5,15,1])
        self.assertEqual(r['second']['xyz'],[5,15,8])

    def test_no_crossing(self):
        r = locate(self.q,self.b,6,20)
        self.assertEqual((r['col'],r['status'],r['crossed']),(20,'maximum_only',False))

    def test_bad_inputs(self):
        for seed,spacing in [(1,2),(20,2),(6,0),(6,np.nan)]:
            with self.assertRaises(ValueError):
                locate(self.q,self.b,seed,spacing)
        for val in [-1,np.nan,5]:
            b = self.b.copy()
            b[2,4] = val
            with self.assertRaises(ValueError):
                locate(self.q,b,6,12)
        for b in (self.b[::-1],self.b[:,:-1],self.b.astype(int)):
            with self.assertRaises(ValueError):
                locate(self.q,b,6,12)

    def test_growth_defects(self):
        for v in (-1,self.b[7,7],self.b[7,6]):
            b = self.b.copy()
            b[7,8] = v
            with self.assertRaises(ValueError):
                locate(self.q,b,6,12)

    def test_files(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            a,b = path/'a.npy',path/'b.npz'
            np.save(a,self.q)
            padded = np.pad(self.b,((3,4),(5,7),(0,0)),constant_values=-1)
            np.savez(b,x=padded)
            with self.assertRaises(ValueError):
                run(a,b,6,12,trim_padding=True)
            with self.assertRaises(ValueError):
                run(a,b,6,12,second_key='x')
            z = run(a,b,6,12,second_key='x',trim_padding=True)
            self.assertEqual((z['second']['source_row'],z['second']['source_col']),(8,20))
            for folder,grid in [(path/'A',self.q),(path/'B',padded)]:
                folder.mkdir()
                (folder/'meta.json').write_text(json.dumps(dict(format='tifxyz',scale=[1,1],level=2)))
                for k,axis in enumerate('xyz'):
                    tifffile.imwrite(folder/(axis+'.tif'),grid[...,k])
            self.assertEqual(run(path/'A',path/'B',6,12,trim_padding=True),z)
            for key,val in [('level',0),('scale',[2,2])]:
                meta = dict(format='tifxyz',scale=[1,1],level=2)
                meta[key] = val
                (path/'B/meta.json').write_text(json.dumps(meta))
                with self.assertRaises(ValueError):
                    run(path/'A',path/'B',6,12,trim_padding=True)


def replay(fits,pairs):
    with Path(__file__).with_name('points.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows)!=43 or {r['case'] for r in rows}!={f'fresh_{i:03d}' for i in range(43)}:
        raise ValueError('incorrect inventory')
    for row in rows:
        name = row['case']
        v = run(fits/(name+'.npz'),pairs/name/'run/surface',40,13*9.4/9.596,
                first_key='wide',trim_padding=True)
        if (any(int(row[k])!=v[k] for k in ('row','col','crossed'))
                or float(row['gap'])!=round(v['median_gap_voxels'],9)):
            raise ValueError('placement changed for '+name)
    print('Matched 43 placements, crossings and published gaps.')


if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--replay':
        replay(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        unittest.main()
