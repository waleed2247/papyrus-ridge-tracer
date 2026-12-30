from dataclasses import replace
import unittest
import numpy as np

from .core import review, _measure
from .test_review import fixture


class HostDiagonal(unittest.TestCase):
    def test_explicit_mode(self):
        grids=fixture('20260102150214',18,shift=4)
        a=review(*grids)
        b=review(*grids,host_diagonal=True)
        self.assertNotIn('triangulation',a.report)
        self.assertEqual(b.report['triangulation'],'top_right_to_bottom_left')
        self.assertEqual(b.report['decision'],a.report['decision'])
        for k in a.previews:
            np.testing.assert_array_equal(a.previews[k],b.previews[k])
        self.assertRaises(ValueError,review,*fixture(),host_diagonal=True)
        self.assertRaises(ValueError,review,*grids,host_diagonal=1)

    def test_split_is_physical(self):
        _,a,_,_=fixture()
        r,c=np.indices((2,2),dtype='f4')
        m=np.ones((2,2),bool)
        g=replace(a,xyz=np.stack((c,r,r*c),-1),valid=m,trusted=m,protected=~m)
        q=np.array([[.5,.5,0.]])
        self.assertGreater(_measure(q,g,g,1)[0].min(),.2)
        self.assertEqual(_measure(q,g,g,1,host_diagonal=True)[0].max(),0)
