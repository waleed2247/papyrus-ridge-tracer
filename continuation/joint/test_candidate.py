"""Synthetic checks. Run with the continuation directory on PYTHONPATH."""
import unittest

import numpy as np

from candidate import _offsets, solve


class GrowthTests(unittest.TestCase):
    def setUp(self):
        self.step = 47.46/9.596
        self.floor = np.array([0, 0, 90])
        self.z = 48.5
        rows, cols = np.indices((40, 80))
        self.sheet = np.stack([28.5 + self.step*cols, 24.5 + self.step*rows,
                               np.full_like(cols, self.z, dtype=float)], axis=-1)
        self.band = self.sheet[:, :40].copy()
        z = np.arange(48)[:, None, None]
        layer = (20 + 180*np.exp(-.5*((z - 24)/1.6)**2)).astype(np.uint8)
        self.ct = np.broadcast_to(layer, (48, 124, 138))

    def test_plane(self):
        for couple in (True, False):
            growth = solve(self.band, self.ct, self.floor, 2, couple=couple)
            self.assertEqual(growth.dtype, np.dtype("<f4"))
            np.testing.assert_allclose(growth, self.sheet[:, 40:], rtol=0, atol=.0001)
            np.testing.assert_array_equal(self.band, self.sheet[:, :40])

    def test_offsets(self):
        # Deliberately uneven heights. Compare tridiagonal and dense solvers.
        heights = np.array([0., 1., .25, .4, 4., 1.])
        points = np.zeros((len(heights), 3))
        points[:, 2] = heights
        axis = np.zeros_like(points)
        axis[:, 2] = 1.
        slope = np.array([0., .2, .3, -.1, -.15, 0.])
        dy = np.full(len(heights)-1, self.step)
        d = np.diff(np.eye(len(heights)), axis=0)
        residual = np.clip(dy*(slope[1:] + slope[:-1])/2 - d @ heights, -2, 2)
        expected = np.linalg.solve(np.eye(len(heights)) + 1.2*d.T @ d, 1.2*d.T @ residual)
        got = _offsets(points, axis, slope, dy)
        np.testing.assert_allclose(got, expected, rtol=0, atol=1e-12)
        self.assertAlmostEqual(got.sum(), 0.)

    def test_reject(self):
        with self.assertRaises(ValueError):
            solve(self.sheet, self.ct, self.floor, 2)
        with self.assertRaises(ValueError):
            solve(self.band, self.ct, self.floor + 1000, 2)
        with self.assertRaises(ValueError):
            solve(self.band, np.zeros_like(self.ct), self.floor, 2)


if __name__ == "__main__":
    unittest.main()
