"""Local crop tests require no human annotations or registered scans."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from local_windows import local, digest, parse_nml


class LocalWindowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.mask = self.root/'mask.npz'
        self.ct = self.root/'ct.npy'
        self.args = dict(name='s88_40_60_80_72', dataset='example-unaligned-test',
                         voxel_um=7.91, confirm_aligned=True, count=1)
        mask = np.zeros((72,)*3,bool)
        mask[16:23,16:23,:] = True
        mask[48:55,:,48:55] = True
        np.savez(self.mask,shape=mask.shape,packed=np.packbits(mask))
        self.volume = (np.indices(mask.shape)[2]+mask*100).astype(np.uint8)
        np.save(self.ct,self.volume,allow_pickle=False)

    def test_both_detectors(self):
        for detector,scale in [('native',1),('three',257)]:
            ct = self.volume if scale==1 else self.volume.astype(np.uint16)*scale
            np.save(self.ct,ct,allow_pickle=False)
            out = self.root/detector
            ids = local(self.mask,self.ct,out,**self.args,detector=detector)
            self.assertEqual(len(ids),1)
            doc = json.loads((out/'centers.json').read_text())
            self.assertEqual(doc['status'],'UNREVIEWED')
            self.assertEqual(doc['detector'],detector)
            self.assertEqual(doc['ct_sha256'],digest(self.ct))
            self.assertEqual(doc['mask_sha256'],digest(self.mask))
            self.assertEqual(doc['nml_sha256'],digest(out/'windows.nml'))
            self.assertEqual(doc['source_nml_sha256'],digest(out/'full.nml'))
            self.assertEqual(doc['origin_zyx'],[40,60,80])
            path = doc['paths'][0]
            seed = parse_nml(out/'windows.nml',origin_zyx=(40,60,80)).fibers[0]
            self.assertEqual(seed.id,ids[0])
            self.assertEqual(path['node_ids'],seed.node_ids.tolist())
            np.testing.assert_array_equal(seed.coords,path['original_zyx'])
            q = np.asarray(path['proposed_zyx'])
            np.testing.assert_array_equal(seed.coords,np.rint(q))
            self.assertGreaterEqual(np.linalg.norm(q[0]-q[-1]),50.)
            with self.assertRaises(ValueError):
                local(self.mask,self.ct,out,**self.args)

    def test_input_checks(self):
        out = self.root/'result'
        for key,bad in [('voxel_um',1.),('confirm_aligned',False),('count',0),
                        ('name','s88_40_60_80_64'),('detector','other'),('dataset','')]:
            with self.assertRaises(ValueError):
                local(self.mask,self.ct,out,**{**self.args,key:bad})
            self.assertFalse(out.exists())
        np.save(self.ct,self.volume.astype(float))
        with self.assertRaises(ValueError):
            local(self.mask,self.ct,out,**self.args)
        self.assertFalse(out.exists())


if __name__=='__main__':
    unittest.main()
