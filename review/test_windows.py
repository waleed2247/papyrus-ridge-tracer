"""Tests for the window scan. Use the pinned ScrollGT environment."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from scan_windows import Choice, propose, rank, windows
from benchmark_windows import control, within_seed


def straight(n):
    return np.column_stack([np.arange(n+1),np.zeros((n+1,2))])


class WindowTests(unittest.TestCase):
    def test_minimum(self):
        self.assertEqual(windows(straight(49)), [])
        self.assertEqual(windows(straight(50)), [(0,51)])

    def test_ranges(self):
        points = straight(105)
        seen = windows(points)
        self.assertEqual(len(set(seen)),len(seen))
        self.assertIn((0,106),seen)
        self.assertIn((55,106),seen)
        self.assertIn((16,67),seen)
        for a,b in seen:
            self.assertGreaterEqual(np.linalg.norm(points[b-1]-points[a]), 50)

    def test_rank_full_and_crops(self):
        a = Choice(1,1,0,70,True,69,1.)
        b = Choice(1,1,0,51,False,50,1.)
        c = Choice(2,2,0,53,True,52,2.)
        self.assertEqual(rank([b,a,c],10),[c,a])
        self.assertEqual(rank([b,a,c],1),[c])
        with self.assertRaises(ValueError):
            rank([b],0)

    def test_span_after_refinement(self):
        points = straight(50)
        shifted = points.copy()
        shifted[0,0] += .1
        shifted[-1,0] -= .2
        shifted[12,1] += .2
        seeds = SimpleNamespace(fibers=[SimpleNamespace(coords=points)])
        with patch('scan_windows.candidates',return_value={'combined':shifted}):
            q,reset = propose(Choice(1,2,0,51,True,50,1.),seeds,None,None)
        self.assertTrue(reset)
        np.testing.assert_array_equal(q[[0,-1]],points[[0,-1]])
        self.assertEqual(q[12,1],.2)

    def test_span_matching(self):
        a = Choice(1,1,0,51,False,50.,1.)
        b = Choice(1,1,2,54,False,51.,1.)
        c = Choice(2,2,0,56,True,55.,2.)
        d = Choice(3,3,0,58,True,57.,2.)
        options = [a,b,c,d]
        self.assertEqual(control([a],options),[(a,c)])
        self.assertEqual(within_seed([a],options),[(a,b)])
        self.assertEqual(control([a,c,d],options),[])


if __name__ == '__main__':
    unittest.main()
