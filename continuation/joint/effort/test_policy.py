import unittest
import numpy as np
from area import eligible,quad_mask,measure,weights,denominator,PITCH_MM
from policy import MODES,action,apply,rank_one


def plane():
    y,x=np.indices((40,80))
    return np.stack([x+10,y+10,0*x+10],2).astype('<f4')


class Effort(unittest.TestCase):
    def test_equal_and_switch(self):
        q={k:plane() for k in MODES}
        self.assertEqual(rank_one(q),dict(priority=0.,peak=0.))
        self.assertEqual(apply(None,q),('wide',{}))
        q['joint'][:,:,2]+=10
        self.assertEqual(rank_one(q),dict(priority=1.,peak=10.))
        self.assertEqual(apply([72,29,20],q)[0],'joint')
        self.assertEqual(action(dict(wide=4,joint=1,pilot=8)),'wide')
        self.assertEqual(action(dict(wide=4.001,joint=1,pilot=8)),'joint')
        self.assertEqual(action(dict(wide=4,joint=1,pilot=8),False),'joint')
        with self.assertRaises(ValueError):
            action(dict(wide=0,joint=-1,pilot=2))

    def test_flat_area(self):
        w=weights(plane())
        self.assertEqual(eligible().sum(),1479)
        self.assertEqual(quad_mask(eligible()).sum(),1377)
        self.assertAlmostEqual(denominator(w),1377*PITCH_MM**2)
        self.assertEqual(measure(w,~eligible()),(denominator(w),0))
        bad=np.zeros((40,40),bool)
        bad[:,10]=True
        self.assertAlmostEqual(measure(w,bad)[0],39*9*PITCH_MM**2)
        bad[:,0]=True
        self.assertEqual(measure(w,bad),(0.,80))

    def test_diagonal_disconnection(self):
        bad=np.ones((40,40),bool)
        bad[:2,:2]=bad[1:3,1:3]=False
        self.assertEqual(measure(np.ones((39,39)),bad)[0],1.)


if __name__=='__main__':
    unittest.main()
