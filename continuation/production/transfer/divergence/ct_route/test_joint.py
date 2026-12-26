import unittest
import numpy as np
from joint import joint
from trace import ribbon


class Joint(unittest.TestCase):
    def test_bent_sheet(self):
        z,x,y=np.ogrid[-8:9,0:385,-128:129]
        v=12*np.sin(x/55)+z*.5
        m=np.exp(-((y-v)/2)**2)
        p=np.array([3400.,2600.,4500.])
        q=joint(25+100*m,m,p,0)
        self.assertTrue(np.array_equal(q[2,0],p))
        self.assertLess(np.abs((q[...,1]-p[1])/4-v[4:13:2,::2,0]).max(),2.5)
        self.assertEqual(ribbon(q,'1451').shape[1],193)

    def test_no_data(self):
        a=np.zeros((17,385,257))
        with self.assertRaises(ValueError):
            joint(a,a,[0,0,0],0)
