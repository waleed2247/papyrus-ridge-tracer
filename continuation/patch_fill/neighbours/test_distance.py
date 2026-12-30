"""Analytic and independently computed checks for the triangle query."""
import unittest

import numpy as np

if __package__:
    from .distance import distances
else:
    from distance import distances


class TestDistance(unittest.TestCase):
    def setUp(self):
        self.grid = np.array([[[0., 0., 0.], [2., 0., 0.]],
                              [[0., 2., 0.], [2., 2., 0.]]])
        self.mask = np.ones((2, 2), bool)

    def test_projection_and_boundary(self):
        p = np.array([[[.4, .1, .7], [1., 2., -1.]],
                      [[1., -1., 0.], [2.6, 2.8, 0.]]])
        d, q, ok = distances(p, self.grid, self.mask, self.mask, radius=1.1)
        self.assertEqual(q.shape, p.shape)
        np.testing.assert_allclose(d, [[.7, 1.], [1., 1.]])
        np.testing.assert_allclose(q, [[[.4, .1, 0], [1, 2, 0]], [[1, 0, 0], [2, 2, 0]]])
        self.assertTrue(ok.all())

    def test_no_vertex_in_range_and_radius_inclusive(self):
        p = [1, 1, .125]
        d, q, ok = distances(p, self.grid, self.mask, self.mask, radius=.125)
        self.assertEqual(d.shape, ())
        self.assertEqual(d, .125)
        np.testing.assert_array_equal(q, [1, 1, 0])
        self.assertTrue(ok)
        d, q, ok = distances(p, self.grid, self.mask, self.mask, radius=.124)
        self.assertFalse(ok)
        self.assertTrue(np.isinf(d) and np.isnan(q).all())

    def test_missing_and_untrusted(self):
        m = self.mask.copy()
        m[1, 0] = False
        p = [[1.9, 0.1, 0], [1, 1, 0], [.1, 1.9, 0]]
        d, q, ok = distances(p, self.grid, self.mask, m, radius=0.)
        np.testing.assert_array_equal(d, [0., 0., 0.])
        np.testing.assert_array_equal(ok, [True, False, False])
        d, q, ok = distances(p, self.grid, m, m, radius=2)
        np.testing.assert_array_equal(ok, True)
        np.testing.assert_allclose(q[-1], [1., 1., 0.])
        self.assertAlmostEqual(d[-1], .9 * np.sqrt(2))
        grid = self.grid.copy()
        grid[1, 0] = np.nan
        d1, q1, ok1 = distances(p, grid, self.mask, self.mask, radius=2)
        np.testing.assert_array_equal(ok, ok1)
        np.testing.assert_array_equal(d, d1)
        np.testing.assert_array_equal(q, q1)

    def test_offset_and_untrusted_tie(self):
        # Two parallel planes separated by a void in grid coordinates.
        grid = np.full((2, 2052, 3), np.nan)
        grid[:, :2] = self.grid
        grid[:, -2:] = self.grid + [0., 0., 2.]
        mask = np.isfinite(grid).all(axis=-1)
        trusted = mask.copy()
        trusted[:, :2] = False
        pts = [[.4, .1, z] for z in (0.3, 1., 1.2)]
        d, q, ok = distances(pts, grid, mask, trusted, radius=1.5)
        np.testing.assert_allclose(d, [.3, 1., .8])
        np.testing.assert_array_equal(ok, [False, False, True])
        self.assertEqual(q[0, 2], 0)
        self.assertEqual(q[-1, 2], 2)

    def test_no_support(self):
        for grid in [np.zeros_like(self.grid), self.grid[:1], self.grid[:, :0]]:
            mask = np.ones(grid.shape[:2], bool)
            d, q, ok = distances([[0, 0, 0]], grid, mask, mask, radius=5)
            self.assertTrue(np.isinf(d).all() and np.isnan(q).all())
            self.assertFalse(ok.any())
        d, q, ok = distances(np.empty((0, 3)), self.grid, self.mask, self.mask, radius=0)
        self.assertEqual(q.shape, (0, 3))
        self.assertEqual(d.shape, ok.shape)

    def test_invalid(self):
        m = self.mask
        for radius in (-1, np.inf, np.nan, [3], True, "1"):
            with self.assertRaises(ValueError):
                distances([1, 1, 0], self.grid, m, m, radius=radius)
        for p, grid, valid, trusted in [
            ([np.nan, 1, 0], self.grid, m, m), ([0, 0], self.grid, m, m),
            ([0, 0, 0], self.grid, m, m[:1]), ([0, 0, 0], self.grid, m.astype(int), m),
            ([0, 0, 0], self.grid[:, :, 1:], m, m)
        ]:
            with self.assertRaises(ValueError):
                distances(p, grid, valid, trusted, radius=2)

    def test_brute_force_bent_surface(self):
        rng = np.random.default_rng(1367)
        grid = rng.normal(size=(6, 5, 3))
        P = rng.uniform(-1.6, 1.6, size=(11, 3))
        mask = rng.random((6, 5)) > .12
        d, q, ok = distances(P, grid, mask, mask, radius=10.)
        self.assertTrue(ok.all())
        for point, got, foot in zip(P, d, q):
            choices = []
            for i in range(5):
                for j in range(4):
                    for mid in ((i+1, j), (i, j+1)):
                        corners = [(i, j), mid, (i+1, j+1)]
                        if not all(mask[c] for c in corners):
                            continue
                        a, b, c = (grid[k] for k in corners)
                        u, v = np.linalg.lstsq(np.array([b-a, c-a]).T, point-a, rcond=None)[0]
                        if min(u, v, 1-u-v) >= 0:
                            choices.append(a + u*(b-a) + v*(c-a))
                        for x, y in ((a, b), (b, c), (c, a)):
                            vec = y - x
                            choices.append(x + vec * np.clip((point-x) @ vec / (vec @ vec), 0, 1))
            expected = min(choices, key=lambda k: np.linalg.norm(point - k))
            self.assertAlmostEqual(got, np.linalg.norm(point - expected), places=10)
            np.testing.assert_allclose(foot, expected, atol=1e-10)


if __name__ == "__main__":
    unittest.main()
