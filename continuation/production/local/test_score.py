import unittest
import numpy as np
from score import boundary, compare


class Evaluation(unittest.TestCase):
    def test_seam(self):
        a=np.zeros((5,6),bool)
        self.assertFalse(boundary(a).any())
        a[2,2]=True
        self.assertEqual(set(zip(*boundary(a).nonzero())),
                         {(2,2),(1,2),(3,2),(2,1),(2,3)})
        a[:]=True
        self.assertTrue(boundary(a)[:,0].all())
        self.assertFalse(boundary(a)[:,1:].any())

    def test_flips_bands(self):
        raw=np.zeros((320,320),bool)
        raw[0,39:41]=True
        smooth=raw.copy()
        smooth[0,39]=False
        local=np.zeros_like(raw)
        local[0,41]=True
        changed=np.zeros_like(raw)
        changed[0,40]=True
        row,bands,panels=compare('A','test',raw,smooth,local,changed)
        self.assertEqual(row['fixed_vs_growpatch'],2)
        self.assertEqual(row['fixed_vs_smooth'],1)
        self.assertEqual(row['seam_fixed'],1)
        self.assertEqual(row['seam_damaged'],1)
        self.assertEqual(row['seam_sites'],4)
        self.assertEqual(sum(b['sites'] for b in bands),102400)
        self.assertEqual(bands[0]['fixed_vs_growpatch'],1)
        self.assertEqual(bands[1]['damaged_vs_smooth'],1)
        self.assertEqual(panels.shape,(5,320,320))


if __name__=='__main__':
    unittest.main()
