import tempfile
import unittest
from pathlib import Path

import numpy as np

if __package__:
    from .trace_v2 import load_mask, trace_v2 as trace
else:
    from trace_v2 import load_mask, trace_v2 as trace


class Tests(unittest.TestCase):
    def test_empty(self):
        m = np.zeros((18, 20, 30), bool)
        labels, unknown = trace(m)
        self.assertFalse(labels.any())
        self.assertFalse(unknown.any())

    def test_short(self):
        m = np.zeros((32, 32, 32), bool)
        m[7:10, 7:10, 7:10] = True
        labels, unknown = trace(m)
        np.testing.assert_equal(labels > 0, m)
        np.testing.assert_equal(unknown, m)

    def test_parallel(self):
        m = np.zeros((50, 39, 47), bool)
        m[:, 8:13, 8:13] = True
        m[:, 22:27, 16:21] = True
        labels, unknown = trace(m)
        np.testing.assert_equal(labels > 0, m)
        self.assertFalse(unknown.any())
        self.assertEqual(len(np.unique(labels[m])), 2)
        self.assertNotEqual(labels[20,10,10], labels[20,24,18])

    def test_input(self):
        with self.assertRaises(ValueError):
            trace(np.zeros((20,20,20), float))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'mask.npz'
            a = np.random.default_rng(2).random((21, 23, 23)) > .6
            np.savez_compressed(path, shape=a.shape, packed=np.packbits(a))
            np.testing.assert_equal(load_mask(path), a)
            np.savez_compressed(path, shape=a.shape, packed=np.packbits(a)[:-1])
            with self.assertRaises(ValueError):
                load_mask(path)


if __name__ == '__main__':
    unittest.main()
