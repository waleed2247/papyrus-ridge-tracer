"""Synthetic controls for the w059 fiber disagreement check."""
import unittest
import numpy as np
from probe import crossing, first_alert, inspect


class Checks(unittest.TestCase):
    def test_streak(self):
        self.assertEqual(first_alert(np.r_[np.zeros(6),np.full(8,6)]),14)
        self.assertEqual(first_alert(-np.full(8,6)),8)
        self.assertEqual(first_alert(np.r_[np.full(7,10),np.full(7,-10)]),0)
        self.assertEqual(first_alert(np.r_[np.full(7,10),np.nan,np.full(7,10)]),0)

    def test_cross(self):
        x=np.arange(-13,15)
        path=np.stack((x,2*x,0*x),-1)
        a,=crossing(path)
        b,=crossing(path[::-1])
        np.testing.assert_array_equal(a,b)
        self.assertEqual(len(list(crossing(path[:21]))),0)

    def test_drift(self):
        x,y=np.meshgrid(np.arange(-20,41),np.arange(-4,5))
        pts=np.stack([x,y,x*0],axis=-1).astype(float)
        band=pts[:,:21]
        fit=pts[:,21:].copy()
        fit[:,:,2]=-np.maximum(0,fit[:,:,0]-10)
        u=np.arange(-12,41)
        path=np.stack([u,u*0,u*0+2],-1)
        for seed_only in [False,True]:
            _,_,_,alert=next(inspect(band,fit,[(1,path)],seed_only))
            self.assertEqual(alert,23)
            _,_,_,alert=next(inspect(band,pts[:,21:],[(1,path)],seed_only))
            self.assertEqual(alert,0)
            self.assertEqual(list(inspect(band,fit,[(1,path+[0,0,5])],seed_only)),[])


if __name__=='__main__':
    unittest.main()
