import unittest
import numpy as np
from selective import choose,propose


class Selective(unittest.TestCase):
    def test_budget_and_stable_tie(self):
        for h in (16,40,320):
            d=np.ones((h,360))
            d[:,:40]=0
            mask,_,fade=choose(d,40)
            self.assertEqual(mask.sum(),mask.size//4)
            self.assertTrue(mask.flat[0])
            self.assertEqual(np.count_nonzero(fade),h*80)
            self.assertTrue((fade[:,:40]==0).all())
            self.assertEqual(fade[0,40],.25)

    def test_abstain(self):
        for x in (.0,.6):
            d=np.full((16,360),x)
            d[:,:40]=0
            self.assertFalse(choose(d,40)[2].any())

    def test_profile_and_guard(self):
        row,col=np.mgrid[:16,:360]
        q=np.stack((100+5*col,100+5*row,100+0*row),-1).astype('<f4')
        out,r=propose(q,40,lambda p: np.zeros(len(p)))
        np.testing.assert_array_equal(out,q)
        self.assertIsNone(r['bias'])
        def sample(p):
            offset=(p[:,0]>=600)*2.
            return (abs(p[:,2]-100-offset)<=1.).astype(float)
        out,r=propose(q,40,sample)
        self.assertGreater(r['max_shift'],1.)
        self.assertLessEqual(r['max_shift'],2.)
        self.assertEqual(sum(r['selected'][0]),2)
        np.testing.assert_array_equal(out[:,:40],q[:,:40])
        self.assertLessEqual((out!=q).any(2).sum(),16*80)

    def test_reject(self):
        for d in (np.ones((40,360)), np.zeros((16,379)), np.full((40,360),np.nan)):
            with self.assertRaises(ValueError):
                choose(d,40)
