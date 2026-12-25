import unittest
from dataclasses import replace

import numpy as np

from alternate import least_seen
from between_samples import sampled, variants
from queue_groups import groups
from rescue import Inputs
from spatial import spans


class StressChecks(unittest.TestCase):
    def test_support_at_every_distance(self):
        a = np.zeros((40,40), bool)
        a[::8,::8] = True
        a[:16] = False
        self.assertTrue(spans(a))
        a[16:24,8:16] = False
        self.assertFalse(spans(a))

    def test_coverage_bound(self):
        self.assertEqual(least_seen(.9911,'pass',200),112)
        self.assertEqual(least_seen(1.,'pass',200),30)
        self.assertEqual(least_seen(.72,'flag',200),25)
        self.assertEqual(least_seen(0.,'flag',200),0)
        with self.assertRaises(ValueError):
            least_seen(.9911,'pass',100)

    def test_samples(self):
        a,b = np.indices((40,48))
        q = np.stack([a+1,b+1,5+a*b/100.],axis=-1).astype('f4')
        v = np.ones(a.shape,bool)
        s = b>=8
        jobs = list(variants(q,v,s))
        self.assertEqual(len(jobs),8)
        for key,g in jobs:
            self.assertEqual(sampled(q,v),sampled(g,v))
            np.testing.assert_array_equal(q[~s],g[~s])
            if key.startswith('bow'):
                amplitude = abs(float(key.split('_')[1]))
                self.assertAlmostEqual(np.linalg.norm(g-q,axis=-1).max(),amplitude,places=4)

    def test_queue_never_discards_an_alert(self):
        x = Inputs(40,True,'pass','flag',.72,300,140)
        y = replace(x,cutter='flag')
        z = replace(x,winding='pass',agree=.98)
        both = list(groups([('a',x,'one',True),('b',y,'one',True),('c',z,'one',False)]))
        self.assertEqual(both[0]['cases'],'a|b')
        self.assertEqual(both[0]['review'],'first')
        self.assertEqual(list(groups([('a',x,'one',True)]))[0]['review'],'second')


if __name__=='__main__':
    unittest.main()
