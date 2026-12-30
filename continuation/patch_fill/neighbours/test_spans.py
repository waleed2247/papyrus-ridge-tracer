"""Endpoint nomination invariants on synthetic native coordinate strips."""
from unittest import TestCase
from unittest.mock import patch,Mock
import numpy as np

if __package__:
    from . import spans
else:
    import spans


class TestSpans(TestCase):
    def setUp(self):
        i,j = np.indices((5,61))
        self.xyz = np.stack((j,i,j+i),axis=-1).astype('f4')
        self.valid = np.ones((5,61),bool)
        self.trusted = self.valid.copy()

    def run_case(self, bad=()):
        def support(points,*args,**kwargs):
            return ~np.isin(points[:,0],bad)
        with patch.object(spans,'_measure_points',side_effect=support):
            return spans._nominate(self.xyz,self.valid,self.trusted,100,200,None,None)

    def test_first_qualifying_pair(self):
        self.trusted[4,25]=False
        got = self.run_case([34])
        self.assertTrue(got['pair_available'])
        self.assertEqual(got['decision'],'HOLD')
        self.assertEqual((got['left_offset'],got['right_offset']),(6,5))
        self.assertEqual((got['left_column'],got['right_column']),(194,205))
        self.assertEqual((got['left_x'],got['left_y'],got['left_z']),(24,2,26))

    def test_veto_interior_hole(self):
        self.valid[0,29]=False
        got = self.run_case()
        self.assertEqual(got['reason'],'missing_xyz_in_span')
        self.assertFalse(got['pair_available'])
        self.assertEqual((got['left_offset'],got['right_offset']),(4,4))
        self.valid[0,29]=True
        self.valid[4,12]=False
        self.assertTrue(self.run_case()['pair_available'])

    def test_ends_and_none(self):
        self.trusted[:,:]=False
        self.assertEqual(self.run_case()['reason'],'neither')
        self.trusted[:,:2]=True
        left = self.run_case()
        self.assertEqual((left['reason'],left['left_offset']),('left_only',29))
        self.assertNotIn('right_x',left)
        self.trusted[:,:2]=False
        self.trusted[:,-2:]=True
        right = self.run_case()
        self.assertEqual((right['reason'],right['right_offset']),('right_only',29))
        self.assertFalse(right['pair_available'])

    def test_per_point_guard(self):
        gaps = np.array([[30,30],[70,29],[80,33],[80,44],[np.inf,100]],float)
        ok = np.array([1,1,0,1,1],bool)
        oppose = np.array([1,1,1,0,1],bool)
        with patch.object(spans,'_measure',return_value=(gaps,ok,oppose)):
            good = spans._measure_points(self.xyz[0,:5],Mock(),Mock(),verify=True)
        self.assertEqual(good.tolist(),[True,False,False,False,False])
        with patch.object(spans,'_measure',side_effect=[(gaps,ok,oppose),(gaps,ok,ok)]):
            self.assertRaises(ValueError,spans._measure_points,self.xyz[0,:5],Mock(),Mock(),verify=True)
