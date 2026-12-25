"""Standalone checks for trilinear interpolation, verified cache reads and Zarr fill."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from numcodecs import Blosc
import numpy as np
from scipy.ndimage import map_coordinates

from coverage_field import Field, read_chunk


class SparseFieldTests(unittest.TestCase):
    def test_sparse_matches_dense(self):
        rng = np.random.default_rng(139)
        dense = rng.integers(0, 256, size=(128,)*3, dtype=np.uint8)
        f = object.__new__(Field)
        f._get = lambda x,y,z: dense[z*64:z*64+64, y*64:y*64+64, x*64:x*64+64]
        np.testing.assert_array_equal(f.crop([45,53,62], [100,77,90]), dense[62:90,53:77,45:100])
        xyz = rng.uniform(1, 126, size=(256, 16, 3))
        xyz[0,0] = [63.5, 63.125, 63.75]
        expected = map_coordinates(dense, np.moveaxis(xyz[...,::-1], -1, 0), order=1, output=float)
        np.testing.assert_allclose(f.sample_field(xyz), expected, atol=1e-10, rtol=0)

    def test_reject_bad_coords(self):
        f = object.__new__(Field)
        for xyz in ([0,0,-1], [12,3313,0], [4,np.nan,3], [1,2]):
            with self.assertRaises(ValueError):
                f.sample_field(xyz)
        self.assertEqual(f.sample_field(np.empty((0,3))).shape, (0,))

    def test_pins_and_fill(self):
        with TemporaryDirectory() as tmp:
            cache = Path(tmp)
            (cache/"presence").mkdir()
            p = cache/"presence"/"31_25_3"
            buf = Blosc().encode(np.full((64,)*3, 17, "u1"))
            pins = {p.name:hashlib.sha256(buf).hexdigest()}
            p.write_bytes(buf)
            self.assertTrue((read_chunk(cache, pins, 3, 25, 31)==17).all())
            p.write_bytes(b"")
            with self.assertRaises(ValueError):
                read_chunk(cache, pins, 3, 25, 31)
            pins[p.name] = hashlib.sha256(b"").hexdigest()
            self.assertFalse(read_chunk(cache, pins, 3, 25, 31).any())
            with self.assertRaises(ValueError):
                read_chunk(cache, pins, 3, 25, 32)


if __name__ == "__main__":
    unittest.main()
