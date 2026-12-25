"""Geometry, equal-priority ties and matched comparisons on small examples."""
import unittest

import numpy as np

from compare import assess, paired
from surface_area import vertex_area


class AnalysisTests(unittest.TestCase):
    def test_triangle_areas_and_holes(self):
        # Rectangle 3 by 4 scan voxels. Both triangles share a diagonal.
        xyz=np.array([[[0,0,0],[3,0,0]],[[0,4,0],[3,4,0]]],float)
        v=np.ones((2,2),bool)
        area,n=vertex_area(xyz,v)
        self.assertEqual(n,2)
        np.testing.assert_allclose(area/.009362**2,[[4,2],[2,4]])
        v[0,1]=False
        area,n=vertex_area(xyz,v)
        self.assertEqual(n,1)
        np.testing.assert_allclose(area/.009362**2,[[2,0],[2,2]])
        v[0,0]=False
        area,n=vertex_area(xyz,v)
        self.assertEqual((n,area.sum()),(0,0))

    def test_rank_cut_through_tie(self):
        data=[dict(size=40,requested=1600,wrong=i,failure=int(i>160))
              for i in (0,160,161,500)]
        r=assess(data,'test','length',1)
        self.assertEqual((r['expected_caught'],r['auc'],r['spearman']),(.5,.5,''))

    def test_matching_requires_both_groups(self):
        seen=np.ones((3,2),bool)
        support=np.array([[1,1],[1,0],[1,0]],bool)
        wrong=np.array([[1,0],[1,1],[1,0]],bool)
        r=paired(seen,support,wrong)
        self.assertEqual((r['pairs'],r['difference_pp']),(1,50.0))
        seen[0,1]=False
        r=paired(seen,support,wrong)
        self.assertEqual((r['pairs'],r['difference_pp']),(0,''))


if __name__=='__main__':
    unittest.main()
