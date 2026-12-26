"""Offline operator tests. Synthetic inputs only, with the CT forecasts mocked."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
import tifffile

import export


class Export(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.smooth,self.run,self.cache,self.out = (root/k for k in ('smooth','run','ct','local'))
        self.cache.mkdir()
        i,j = np.indices((320,360))
        self.xyz = np.stack((500+5*j,500+5*i,1300+0*j),axis=2).astype('<f4')
        for directory in (self.run/'surface',self.smooth/'surface.tifxyz'):
            directory.mkdir(parents=True)
            meta = dict(format='tifxyz',scale=[9.362/47.46]*2,volume=export.VOLUME,level=0)
            (directory/'meta.json').write_text(json.dumps(meta))
            for c,key in enumerate('xyz'):
                tifffile.imwrite(directory/(key+'.tif'),self.xyz[...,c],metadata=None)
        Image.fromarray((j<40).astype('u1')).save(self.run/'known.png')
        Image.fromarray((j>=40).astype('u1')).save(self.run/'area.png')
        sha = export.digest(self.xyz)
        audit = dict(mode='smooth',input_sha256=sha,output_sha256=sha,seed_vertices=12800,
                     volume=export.VOLUME,level=0,pitch_um=9.362,updated=0,max_displacement_voxels=0.)
        (self.smooth/'audit.json').write_text(json.dumps(audit))
        self.args = self.smooth,self.run,self.cache,self.out

    def test_proposal_and_readback(self):
        wide = self.xyz.copy()
        wide[100:160,40:72,2] += 9
        with patch.object(export,'support',return_value={}), \
                patch.object(export,'forecasts',return_value=(wide,wide)) as forecast:
            record = export.export(*self.args)
        band,cache,pins = forecast.call_args.args
        self.assertEqual(band.dtype,np.float64)
        self.assertTrue(np.array_equal(band,self.xyz[:,:40]))
        self.assertEqual((cache,pins),(self.cache,{}))
        self.assertEqual(record['status'],'review')
        self.assertEqual(record,json.loads((self.out/'audit.json').read_text()))
        q = export.read(self.out/'surface.tifxyz')
        self.assertEqual(export.digest(q),record['output_sha256'])
        self.assertTrue(np.array_equal(q[:,:40],self.xyz[:,:40]))
        self.assertTrue(np.array_equal(q[:,136:],self.xyz[:,136:]))
        self.assertTrue(np.array_equal(self.xyz,export.read(self.smooth/'surface.tifxyz')))
        self.assertEqual(np.count_nonzero(tifffile.imread(self.out/'shift_vox.tif')),
                         record['proposal']['changed'])
        with self.assertRaises(ValueError):
            export.export(*self.args)

    def test_reject_corrupt_smooth_and_original(self):
        for p in (self.smooth/'surface.tifxyz',self.run/'surface'):
            changed = self.xyz[...,2].copy()
            changed[50,70] += 1
            tifffile.imwrite(p/'z.tif',changed,metadata=None)
            with self.assertRaisesRegex(ValueError,'audit mismatch'):
                export.export(*self.args)
            self.assertFalse(self.out.exists())
            tifffile.imwrite(p/'z.tif',self.xyz[...,2],metadata=None)

    def test_bad_pin(self):
        key = '2_1_2_3'
        (self.cache/key).write_bytes(bytes(128**3))
        file = self.cache/'pins.json'
        file.write_text(json.dumps({key:'wrong'}))
        with patch.object(export.edge,'cover',return_value=[(1,2,3)]):
            with self.assertRaisesRegex(ValueError,'CT pin'):
                export.export(*self.args,pins=file)
        self.assertFalse(self.out.exists())

    def test_reject_geometric_failure(self):
        with patch.object(export,'support',return_value={}), \
                patch.object(export,'forecasts',return_value=(self.xyz,self.xyz)), \
                patch.object(export,'inspect',return_value={'new_folds':1}):
            with self.assertRaisesRegex(ValueError,'unsafe proposal'):
                export.export(*self.args)
        self.assertFalse(self.out.exists())


if __name__=='__main__':
    unittest.main()
