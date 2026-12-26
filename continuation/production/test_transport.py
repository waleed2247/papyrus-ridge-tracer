"""Synthetic regression tests for transport.py. No scroll data required."""
import unittest

import numpy as np

import transport


def sheet(factor=2, n=40, cell=5., radius=None):
    # Construct in the crop's native XYZ before shifting the origin.
    shape = (83, 144, 145)
    floor = np.array([52, 34, 80])
    offset = factor*floor[::-1]
    z, x = np.ogrid[:shape[0], :shape[2]]
    z = z*factor+(factor-1)/2 - 52
    x = x*factor+(factor-1)/2 - 64
    depth = z if radius is None else np.hypot(x, z-radius)-radius
    image = np.rint(180*np.exp(-.5*(depth/3.)**2)).astype(np.uint8)
    ct = np.broadcast_to(image[:, None, :], shape).copy()
    y, j = np.mgrid[:n, -10:n+1]
    x = j*cell
    if radius is None:
        z = np.zeros_like(x)
    else:
        z = radius*(1-np.cos(x/radius))
        x = radius*np.sin(x/radius)
    xyz = np.stack((64+x, 46+y*cell, 52+z), -1)+offset
    return (xyz[:, :11], ct, floor, factor, cell), xyz[:, 11:]


class TransportTest(unittest.TestCase):
    def test_plane_and_row_reversal(self):
        (seed, ct, origin, factor, pitch), target = sheet()
        before = seed.copy()
        for stride in (1, -1):
            out, valid = transport.solve(seed[::stride], ct, origin, factor, pitch)
            self.assertTrue(valid.all())
            self.assertEqual(out.dtype, np.dtype('<f4'))
            self.assertEqual(valid.dtype, np.dtype(bool))
            np.testing.assert_allclose(out, target[::stride], atol=.001)
        np.testing.assert_array_equal(seed, before)

    def test_curved_sheet(self):
        args, target = sheet(radius=320.)
        out, valid = transport.solve(*args)
        self.assertTrue(valid.all())
        self.assertLess(np.linalg.norm(out-target, axis=-1).max(), 1.5)

    def test_no_support_and_clipped_crop(self):
        (seed, ct, origin, factor, pitch), _ = sheet()
        none, mask = transport.solve(seed, np.full_like(ct, 80), origin, factor, pitch)
        self.assertFalse(mask.any())
        self.assertTrue((none == -1).all())
        out, mask = transport.solve(seed, ct[:, :, :96], origin, factor, pitch)
        self.assertTrue(mask[:, :10].all())
        self.assertFalse(mask[:, -1].any())
        self.assertFalse((mask[:, 1:] & ~mask[:, :-1]).any())
        self.assertTrue((out[~mask] == -1).all())

    def test_disconnected_rows(self):
        rng = np.random.default_rng(6)
        gap = rng.normal(size=(8, 3))
        live = np.array([1,1,1,0,1,1,0,0,1], bool)
        step = np.diff(np.eye(len(live)), axis=0)
        weights = np.diag(4.*(live[:-1] & live[1:]))
        ref = np.linalg.solve(np.eye(len(live))+step.T@weights@step, step.T@weights@gap)
        np.testing.assert_allclose(transport._adjust(gap, live), ref, atol=1e-12)

    def test_invalid_inputs(self):
        (seed, ct, origin, factor, pitch), _ = sheet()
        for bad in (seed[:, :5], -seed, seed*np.nan, np.zeros_like(seed)):
            with self.assertRaises(ValueError):
                transport.solve(bad, ct, origin, factor, pitch)
        with self.assertRaises(ValueError):
            transport.solve(seed, ct, origin, 1, pitch)


if __name__ == '__main__':
    unittest.main()
