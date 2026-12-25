import unittest
import numpy as np

from cards import category
from measure import extension, BAND, OVER, HALF, CELL, geometry, trace_map, long_chains
from interpolate import Sampler
from scipy.ndimage import map_coordinates


class Fixture:
    # A continuous synthetic field spanning a corner shared by eight chunks.
    def __init__(self):
        z,y,x=np.ogrid[:128,:128,:128]
        self.grid=((3*z+7*x+y)%256).astype('u1')

    def _get(self,x,y,z):
        return self.grid[z*64:z*64+64,y*64:y*64+64,x*64:x*64+64]

    def to_field(self,points):
        return np.asarray(points)


class Checks(unittest.TestCase):
    def setUp(self):
        y,x=np.indices((16,BAND+16))
        self.q=np.stack([100+x*CELL,100+y*CELL,x*0+80],axis=-1).astype(float)
        self.v=np.ones_like(x,bool)
        self.n,self.u=geometry(self.q,self.v)

    def test_tile_seams(self):
        fx=Fixture()
        xyz=np.random.default_rng(1).uniform(59,69,(2000,3))
        src=Sampler(fx,xyz)
        ref=map_coordinates(fx.grid,xyz[:,::-1].T,order=1,output=np.float64)
        np.testing.assert_allclose(src.sample_field(xyz),ref,rtol=0,atol=1.e-9)

    def test_rectangles(self):
        seed=self.v.copy()
        seed[:,BAND:]=False
        extension(self.q,self.v,seed,~seed)
        bad=self.v.copy()
        bad[1,1]=False
        with self.assertRaises(ValueError):
            extension(self.q,bad,seed,~seed)

    def test_area(self):
        # Long chain through both regions. Overlap never counts twice.
        x=np.arange(OVER*(self.q.shape[1]-1)+1)
        points=np.stack([x*0+8*OVER,x*0+HALF,x],-1)
        def measure(pts):
            return trace_map(self.q,self.n,self.v,pts,np.ones(len(pts),int))
        a=measure(points)
        b=measure(np.vstack([points,points]))
        np.testing.assert_array_equal(a['local2'],b['local2'])
        self.assertEqual((a['local2']<=36).sum(),16*3)
        np.testing.assert_array_equal(a['local2'],a['seed2'])
        self.assertEqual((measure(points[x>=BAND*OVER])['seed2']<=36).sum(),0)
        self.v[8,BAND+1]=False
        c=measure(points)
        self.assertEqual(category(self.v[:,BAND:],c['local2'],c['seed2'])[8,1],0)

    def test_offset_and_empty(self):
        for distance in (6,7):
            p=np.array([[20,HALF+distance,OVER*BAND]])
            m=trace_map(self.q,self.n,self.v,p,np.array([1]))
            self.assertEqual((m['local2']<=36).sum(),int(distance==6))
        pts,ids=long_chains(np.zeros((21,33,54),bool))
        self.assertEqual(len(pts),0)
        empty=trace_map(self.q,self.n,self.v,pts,ids)
        self.assertTrue(np.isinf(empty['local2']).all())


if __name__=='__main__':
    unittest.main()
