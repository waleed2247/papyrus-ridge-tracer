"""Contour geometry is checked with constructed surfaces and no CT downloads."""
import base64
import hashlib
import io
import unittest

import numpy as np
from PIL import Image

if __package__:
    from .sections import contours, match, check_image
else:
    from sections import contours, match, check_image


class TestSections(unittest.TestCase):
    def setUp(self):
        self.f = np.array([10.,20.,30.])
        self.u = np.array([1.,0.,0.])
        self.v = np.array([0.,1.,0.])
        r,c = np.indices((2,2))
        self.grid = self.f + np.stack((c,r,2*c-1),axis=-1)

    def section(self,grid):
        return contours(grid,self.f,self.u,self.v)

    def test_oblique_section(self):
        # A tilted scanner plane with orthonormal in-plane axes.
        u = np.array([.6,.8,0])
        v = np.array([0.,0.,1.])
        n = np.cross(u,v)
        r,c = np.indices((3,4))
        grid = self.f + c[...,None]*u + r[...,None]*v + (2*c-3)[...,None]*n
        lines = contours(grid,self.f,u,v)
        expected = np.array([[1.5,i/2,1.5,(i+1)/2] for i in range(4)])
        self.assertLess(match(lines,expected),1e-12)
        self.assertLess(match(contours(grid,self.f,-u,v),expected*[-1,1,-1,1]),1e-12)

    def test_nonplanar_diagonal(self):
        # Single high corner at upper left. TR–BL produces one short segment.
        self.grid[...,2] = [[31,29],[29,29]]
        self.assertEqual(match(self.section(self.grid),[[.5,0,0,.5]]),0)

    def test_no_invented_lines(self):
        for heights in ([[32,32],[33,33]],[[30,32],[33,33]]):
            self.grid[...,2] = heights
            self.assertEqual(self.section(self.grid).shape,(0,4))
        self.grid[...,2] = [[31,30],[30,29]]
        self.assertEqual(match(self.section(self.grid),[[0,1,1,0]]),0)
        self.grid[...,2] = [[30,31],[29,29]]
        self.assertEqual(match(self.section(self.grid),[[0,0,.5,.5],[.5,.5,1,.5]]),0)
        self.grid[...,2] = 30
        self.assertRaises(ValueError,self.section,self.grid)

    def test_edges_and_bounds(self):
        r,c = np.indices((3,5))
        grid = self.f + np.stack((c,r,r-1),axis=-1)
        expected = np.array([[i,1,i+1,1] for i in range(4)])
        self.assertEqual(match(self.section(grid),expected),0)
        self.assertEqual(match(self.section(grid[:,:2]),expected[:1]),0)

    def test_reject_bad_evidence(self):
        for shape in [np.zeros((3,4,2)),self.grid[:,:1],self.grid*-1,self.grid*np.nan]:
            self.assertRaises(ValueError,self.section,shape)
        for u in ([1,0],self.v,2*self.u,[np.nan,0.,0.]):
            self.assertRaises(ValueError,contours,self.grid,self.f,u,self.v)

    def test_endpoint_matching(self):
        a = self.section(self.grid)
        self.assertEqual(match(a,a[::-1, [2,3,0,1]]),0.)
        self.assertGreater(match(a,a[:1]),.0005)
        self.assertGreater(match(a,a+.0006),.0005)
        self.assertGreater(match(np.repeat(a[:1],2,axis=0),a),.0005)

    def test_archived_image_contract(self):
        for mode,size in [('L',397), ('L',396), ('RGB',397)]:
            img = Image.new(mode,(size,size))
            data = io.BytesIO()
            img.save(data,format='PNG')
            payload = base64.b64encode(data.getvalue()).decode('ascii')
            digest = hashlib.sha256(img.tobytes()).hexdigest()
            if mode=='L' and size==397:
                check_image(payload,digest)
                self.assertRaises(ValueError,check_image,payload,'0'*64)
            else:
                self.assertRaises(ValueError,check_image,payload,digest)


if __name__=='__main__':
    unittest.main()
