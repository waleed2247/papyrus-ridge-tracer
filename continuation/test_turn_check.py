"""Small independent checks on confidence, interpolation, seams and coverage."""
import unittest

import numpy as np

from turn_check import cloud, DTYPE, rows, status, winding


class TestTurns(unittest.TestCase):
    def test_grid(self):
        q = np.array([[[51,61,22],[67,61,22]],[[51,77,22],[67,77,22]]],float)
        mask = np.array([[90,90],[90,255]])
        xyz,safe = cloud(q,mask,np.ones((2,2,2),bool))
        self.assertEqual(len(xyz),25)
        np.testing.assert_allclose(xyz[12],[59,69,22])
        self.assertFalse(safe[12])
        self.assertTrue(safe[0])
        self.assertEqual(safe.sum(),9)
        q[1,1] = 0
        self.assertEqual(len(cloud(q,mask,np.ones((2,2,2),bool))[0]),0)

    def test_thresholds(self):
        a = np.zeros((6,2),DTYPE)
        a["turn"] = [55,56]
        a["clear"] = True
        a["d"] = [[4,8],[5,12],[2,10],[2,10],[3,5],[0,0]]
        a["turn"][2,0] = 49
        a["clear"][3,0] = False
        np.testing.assert_array_equal(status(a),[0,1,2,3,4,4])

    def test_seam_and_missing(self):
        a = np.zeros((3,2),DTYPE)
        a["turn"] = [54,55]
        a["clear"] = True
        a["d"] = [1,12]
        a["p"][:,0] = [-1,100,1]
        b = a.copy()
        b["turn"][:,0] = 55
        b["p"][0,0] = [1,100,1]
        centre = np.array([[0,2],[0,0],[0,0]])
        dw = winding(b[:,0],centre)-winding(a[:,0],centre)
        self.assertLess(abs(dw[0]),.01)
        self.assertAlmostEqual(dw[1],1)
        r = list(rows(["case"],np.zeros(3,int),a["p"][:,0],b["p"][:,0],
                      np.array([True,True,False]),a,b,np.array([12.,15.,16.]),centre))
        self.assertEqual([r[0][k] for k in ("same","different","seam_same","given_target_missing")],[1,1,1,1])
        self.assertEqual(r[1]["total"],2)


if __name__=="__main__":
    unittest.main()
