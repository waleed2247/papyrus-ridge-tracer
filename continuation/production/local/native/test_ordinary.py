import unittest
from types import SimpleNamespace
import numpy as np
from ordinary import region, selection, transfer, io


def flat():
    y,x=np.mgrid[:16,:30]
    q=np.stack((500+20*x,500+20*y,np.full_like(y,910)),axis=-1).astype('<f4')
    keep=np.zeros(y.shape,bool)
    keep[3:13,4:14]=True
    return q,keep


class NativeTests(unittest.TestCase):
    def test_directions(self):
        q,mask=flat()
        for side in io.TURNS:
            src=io.restore(q,side)
            ok=io.restore(mask,side)
            gen=np.where(ok,1,2)
            s=SimpleNamespace(valid=np.ones_like(ok),channels={'generations.tif':gen})
            self.assertTrue(np.array_equal(ok,selection(s,None)))
            grid=region(io.orient(src,side),io.orient(ok,side),20,9.596)
            fit,n,rr,cc,_=grid
            self.assertEqual(fit.shape,(37,74,3))
            self.assertEqual(cc[n-1],13)
            self.assertTrue(np.array_equal(transfer(q,~mask,grid,fit)[0],q))
            edited=fit.copy()
            edited[:,n:,2]+=1
            out,j=transfer(q,~mask,grid,edited)
            self.assertEqual(j,0)
            self.assertTrue(np.array_equal(out[mask],q[mask]))
            self.assertTrue((out!=q).any())
            self.assertFalse((out[:,:14]!=q[:,:14]).any())

    def test_checked_subset(self):
        q,mask=flat()
        s=SimpleNamespace(valid=np.ones_like(mask),channels={})
        self.assertTrue(np.array_equal(mask,selection(s,[3,4,10,10])))
        with self.assertRaises(ValueError):
            selection(s,None)
        mask[4,6]=False
        with self.assertRaises(ValueError):
            region(q,mask,20,9.596)

    def test_missing_area(self):
        q,mask=flat()
        q[5,17]=-1
        self.assertIsNone(region(q,mask,20,9.596))

    def test_edge_never_follows_growth(self):
        q,mask=flat()
        seed=region(q,mask,20,9.596)[0][:,:37]
        q[:,14:]+=23
        second=region(q,mask,20,9.596)[0][:,:37]
        self.assertTrue(np.array_equal(seed,second))
