import unittest
import numpy as np
from check_joint import maximum


class PathTest(unittest.TestCase):
    def test_before_arrival(self):
        q=np.array([[0.,0,0],[10,0,0],[20,0,0],[30,0,0]])
        z=q.copy()
        z[-1,1]=100
        self.assertEqual(maximum(q,z,np.array([15.,0,0])),0.)
        z[1,1]=8
        self.assertAlmostEqual(maximum(q,z,np.array([19.,0,0])),8*2.399)

    def test_prefix(self):
        q=np.array([[0.,0,0],[10,0,0],[20,0,0],[30,0,0]])
        z=q.copy()
        z[2:]=-1
        self.assertTrue(np.isinf(maximum(q,z,np.array([19.,0,0]))))
