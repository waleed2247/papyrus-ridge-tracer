import unittest
import numpy as np
from compare import compare


def plane(s):
    r,c=np.mgrid[:3601:s,:3601:s]
    return np.stack((100+r,100+c,200+0*r),axis=2).astype(float)


class Compare(unittest.TestCase):
    def test_coplanar_and_reversed(self):
        m,u,p=compare(plane(48),plane(154)[::-1]+[15,19,0],1,48)
        self.assertEqual(p,[])
        self.assertGreater(np.isfinite(m).sum(),2000)
        self.assertLess(np.nanmax(m),.001)

    def test_offset(self):
        m,u,p=compare(plane(48),plane(154)+[0,0,100],1,48)
        self.assertEqual(p,[])
        self.assertAlmostEqual(np.nanmedian(m),100)

    def test_split(self):
        a=plane(48)
        a[:,:,2]+=np.clip((a[:,:,1]-1600)*.25,0,115)
        m,u,p=compare(a,plane(154),1,48)
        self.assertTrue(p)
        self.assertLess(abs(a[tuple(p[0])][1]-1844),120)

    def test_hole_and_crop(self):
        b=plane(154)[:20]
        b[9:13,9:13]=-1
        m,u,p=compare(plane(48),b,1,48)
        self.assertFalse(np.isfinite(m[34,34]))
        self.assertEqual(p,[])
