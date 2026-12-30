import unittest
import numpy as np
from scipy.spatial.distance import cdist
from vertex import score_maps, PITCH, RADIUS

class VertexChecks(unittest.TestCase):
    def test_sparse_and_boundaries(self):
        for seed in range(5):
            rng=np.random.default_rng(seed)
            xyz=rng.uniform(0,180,(14,16,3)).astype(np.float32)
            valid=rng.random(xyz.shape[:-1])>.25
            low=rng.uniform(0,135,(64,3)).astype(np.float32)
            high=rng.uniform(45,180,(64,3)).astype(np.float32)
            score,edges=score_maps(xyz,valid,low,high)
            gap=[]
            for cloud in low, high:
                d=cdist(xyz.reshape(-1,3),cloud).min(1).reshape(valid.shape)*PITCH
                d[(d>RADIUS)|~valid]=np.nan
                gap.append(d)
            e=np.abs(np.diff(gap[0]-gap[1],axis=1))
            e[~np.isfinite(e)]=-np.inf
            np.testing.assert_allclose(edges,e)
            expected=np.full(valid.shape,-np.inf)
            for r in range(2,valid.shape[0]-2):
                for c in range(3,valid.shape[1]-4):
                    if valid[r,c]:
                        expected[r,c]=max(e[i,j] for i in range(r-2,r+3) for j in range(c-3,c+4))
            np.testing.assert_allclose(score,expected)
    def test_no_outer(self):
        a=np.zeros((15,17,3))
        low=np.array([[0.,0,1]])
        high=np.array([[0.,0,60]])
        s,e=score_maps(a,np.ones(a.shape[:2],bool),low,high)
        self.assertTrue(np.isneginf(s).all() and np.isneginf(e).all())
    def test_last_edge(self):
        a=np.zeros((5,8,3))
        a[-1,-1,2]=2
        s,e=score_maps(a,np.ones((5,8),bool),np.array([[0.,0,-5]]),np.array([[0.,0,5]]))
        self.assertEqual(np.isfinite(s).sum(),1)
        self.assertAlmostEqual(s[2,3],4*PITCH)
if __name__=='__main__':
    unittest.main()
