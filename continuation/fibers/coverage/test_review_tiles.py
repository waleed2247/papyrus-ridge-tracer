"""Regression tests on synthetic transverse windows."""
import unittest

import numpy as np
from review_tiles import experiment


class WindowTest(unittest.TestCase):
    def test_one_per_depth_band(self):
        v=np.ones((16,16),bool)
        w=np.zeros_like(v)
        w[:8]=True
        d=np.where(w,40.,36.)
        a=experiment(v,d,w,w)
        self.assertEqual(a['review_cells'],128)
        self.assertEqual(a['local_expected_wrong'],128)
        self.assertEqual(a['presence_expected_wrong'],0)
        self.assertEqual(a['random_expected_wrong'],64)
        self.assertEqual(a['local_tie_bands'],0)

    def test_tie_and_singleton(self):
        v=np.ones((16,16),bool)
        v[0,10]=False
        w=np.zeros_like(v)
        w[:5,:7]=True
        w[:,8:]=True
        a=experiment(v,np.zeros(v.shape),v,w)
        self.assertEqual(a['review_cells'],64)
        self.assertEqual(a['single_windows'],1)
        self.assertEqual(a['incomplete_windows'],1)
        self.assertEqual(a['eligible_bands'],1)
        self.assertEqual(a['local_tie_bands'],1)
        self.assertEqual(a['local_expected_wrong'],17.5)
        self.assertEqual(a['random_expected_wrong'],17.5)

    def test_all_missing(self):
        v=np.zeros((16,16),bool)
        with self.assertRaises(ValueError):
            experiment(v,np.zeros(v.shape),v,v)


if __name__=='__main__':
    unittest.main()
