"""Boundary and layout checks for benchmark-target labels."""
import unittest

import numpy as np
from wrong_cells import mask


class WrongCells(unittest.TestCase):
    def test_threshold_and_coverage(self):
        e=np.array([[-6.,5.99,6.,0.,np.nan]])
        s=np.ones_like(e,bool)
        c=np.array([[True,True,True,False,False]])
        flags=mask(dict(error=e,covered=c),s,12)
        np.testing.assert_array_equal(flags,[True,False,True,True,True])

    def test_target_order(self):
        s=np.zeros((5,6),bool)
        s[1:3,2:4]=True
        e=np.zeros(s.shape)
        e[1,3]=9
        e[3,2]=9
        bad=mask(dict(error=e,covered=np.ones_like(s)),s,14).reshape(2,2)
        np.testing.assert_array_equal(bad,[[False,True],[False,False]])

    def test_invalid_distance(self):
        s=np.ones((1,2),bool)
        with self.assertRaises(ValueError):
            mask(dict(error=np.array([[0.,np.nan]]),covered=s),s,13)


if __name__=='__main__':
    unittest.main()
